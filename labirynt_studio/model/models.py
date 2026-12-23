"""Struktury danych modelu dla Labirynt Studio."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Union
from .packing import pack_xy, unpack_xy, SCREEN_WIDTH_CHARS, SCREEN_HEIGHT_CHARS


@dataclass
class ObjectSize:
    width: int = 2
    height: int = 2


@dataclass
class ObjectFlags:
    blocking: bool = False
    interactive: bool = False
    secret: bool = False


@dataclass
class ObjectDefinition:
    id: str
    code: int
    size: ObjectSize = field(default_factory=ObjectSize)
    flags: ObjectFlags = field(default_factory=ObjectFlags)
    tiles: List[int] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


@dataclass
class ObjectInstance:
    code: int
    x: int
    y: int

    @property
    def packed_xy(self) -> int:
        return pack_xy(self.x, self.y)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "packed_xy": self.packed_xy
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ObjectInstance":
        code = int(data.get("code", 0))
        if "packed_xy" in data:
            x, y = unpack_xy(int(data["packed_xy"]))
        else:
            x = int(data.get("x", 0))
            y = int(data.get("y", 0))
        return cls(code=code, x=x, y=y)


@dataclass
class Screen:
    id: str
    objects: List[ObjectInstance] = field(default_factory=list)

    def get_object_at(self, x: int, y: int, object_defs: Optional[Dict[int, ObjectDefinition]] = None) -> Optional[ObjectInstance]:
        """Zwraca instancję obiektu pokrywającą podany punkt (x, y) w znakach."""
        for inst in reversed(self.objects):
            w, h = 2, 2
            if object_defs and inst.code in object_defs:
                obj_def = object_defs[inst.code]
                w = obj_def.size.width
                h = obj_def.size.height
            if inst.x <= x < inst.x + w and inst.y <= y < inst.y + h:
                return inst
        return None

    def get_overlapping_object(
        self,
        x: int,
        y: int,
        width: int = 2,
        height: int = 2,
        object_defs: Optional[Dict[int, ObjectDefinition]] = None,
        exclude: Optional[ObjectInstance] = None,
    ) -> Optional[ObjectInstance]:
        """Zwraca pierwszą instancję obiektu, której obszar pokrywa się z [x, x+width) x [y, y+height)."""
        for inst in self.objects:
            if inst is exclude:
                continue
            iw, ih = 2, 2
            if object_defs and inst.code in object_defs:
                obj_def = object_defs[inst.code]
                iw = obj_def.size.width
                ih = obj_def.size.height
            # Sprawdzenie nachodzenia prostokątów (AABB overlap)
            if x < inst.x + iw and x + width > inst.x and y < inst.y + ih and y + height > inst.y:
                return inst
        return None

    def can_place_object(
        self,
        x: int,
        y: int,
        width: int = 2,
        height: int = 2,
        object_defs: Optional[Dict[int, ObjectDefinition]] = None,
        exclude: Optional[ObjectInstance] = None,
    ) -> bool:
        """Sprawdza, czy obiekt o wymiarach width x height mieści się na ekranie i nie nachodzi na żaden inny obiekt."""
        if x < 0 or y < 0:
            return False
        if x + width > SCREEN_WIDTH_CHARS or y + height > SCREEN_HEIGHT_CHARS:
            return False
        return self.get_overlapping_object(x, y, width, height, object_defs=object_defs, exclude=exclude) is None

    def can_place_instance(
        self,
        instance: ObjectInstance,
        object_defs: Optional[Dict[int, ObjectDefinition]] = None,
        exclude: Optional[ObjectInstance] = None,
    ) -> bool:
        """Sprawdza, czy instancja obiektu może zostać umieszczona na ekranie bez kolizji."""
        w, h = 2, 2
        if object_defs and instance.code in object_defs:
            obj_def = object_defs[instance.code]
            w = obj_def.size.width
            h = obj_def.size.height
        return self.can_place_object(instance.x, instance.y, w, h, object_defs=object_defs, exclude=exclude or instance)



ENEMY_SPEEDS = ("slow", "medium", "fast")


@dataclass(frozen=True)
class EnemyAssignment:
    """Przeciwnik na jednej pozycji labiryntu: ID sprite'a i szybkość lotu."""
    enemy: Union[int, str]
    speed: str = "medium"


# Rejestry kolorów, które można ustawić osobno dla labiryntu. Tło jest zawsze czarne.
LABYRINTH_COLORS = ("PF0", "PF1", "PF2", "PF3_INV")


@dataclass
class Labyrinth:
    id: str
    name: str = ""
    screens: List[str] = field(default_factory=list)
    # Przeciwnicy na kolejnych pozycjach. Ten sam ekran może wystąpić kilka razy, za każdym razem z innym.
    enemies: List[Optional[EnemyAssignment]] = field(default_factory=list)
    # Wartości kolorów Atari dla rejestrów z LABYRINTH_COLORS. Brakujące pochodzą z colors.yaml.
    colors: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._align_enemies()

    def _align_enemies(self) -> None:
        missing = len(self.screens) - len(self.enemies)
        self.enemies = self.enemies[:len(self.screens)] + [None] * max(0, missing)

    def set_enemy(self, position: int, enemy: Optional[EnemyAssignment]) -> None:
        self._align_enemies()
        self.enemies[position] = enemy

    def add_screen(self, screen_id: str) -> None:
        self._align_enemies()
        self.screens.append(screen_id)
        self.enemies.append(None)

    def remove_screen_at(self, position: int) -> None:
        self._align_enemies()
        self.screens.pop(position)
        self.enemies.pop(position)

    def swap_screens(self, first: int, second: int) -> None:
        self._align_enemies()
        for items in (self.screens, self.enemies):
            items[first], items[second] = items[second], items[first]


@dataclass
class ProjectResources:
    objects: str = "objects.yaml"
    colors: str = "colors.yaml"
    charset: str = "game.fnt"
    enemies: str = "../sprites/enemies-2bit.sprite.json"


@dataclass
class Project:
    name: str = "Jabberwocky"
    resources: ProjectResources = field(default_factory=ProjectResources)
    screens: List[Screen] = field(default_factory=list)
    labyrinths: List[Labyrinth] = field(default_factory=list)

    def get_screen(self, screen_id: str) -> Optional[Screen]:
        for s in self.screens:
            if s.id == screen_id:
                return s
        return None

    def add_screen(self, screen: Screen) -> None:
        self.screens.append(screen)

    def remove_screen(self, screen_id: str) -> bool:
        for idx, s in enumerate(self.screens):
            if s.id == screen_id:
                self.screens.pop(idx)
                # Usunięcie odwołań z labiryntów
                for lab in self.labyrinths:
                    for position in reversed(range(len(lab.screens))):
                        if lab.screens[position] == screen_id:
                            lab.remove_screen_at(position)
                return True
        return False

    def duplicate_screen(self, source_id: str, new_id: str) -> Optional[Screen]:
        source = self.get_screen(source_id)
        if not source:
            return None
        new_objects = [ObjectInstance(code=obj.code, x=obj.x, y=obj.y) for obj in source.objects]
        new_screen = Screen(id=new_id, objects=new_objects)
        self.screens.append(new_screen)
        return new_screen

    def get_labyrinth(self, lab_id: str) -> Optional[Labyrinth]:
        for lab in self.labyrinths:
            if lab.id == lab_id:
                return lab
        return None
