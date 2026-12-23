"""Panel boczny zarządzania labiryntami i przypisywaniem do nich ekranów."""

from functools import partial
from typing import Dict, Optional, Set, Tuple
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, 
    QPushButton, QInputDialog, QMessageBox, QLabel, QSplitter,
    QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QComboBox, QGridLayout
)
from PySide6.QtCore import Qt, Signal
from sprite_studio.palette import AtariColorDialog, get_atari_rgb
from ..io.enemies_loader import EnemiesLibrary
from ..model.models import ENEMY_SPEEDS, LABYRINTH_COLORS, EnemyAssignment, Labyrinth, Project
from ..rendering.palette import AtariPalette

SPEED_NAMES = dict(zip(ENEMY_SPEEDS, ("wolno", "średnio", "szybko")))
COLOR_NAMES = dict(zip(LABYRINTH_COLORS, ("PF0", "PF1", "PF2", "PF3 (znaki w inwersie)")))


class LabyrinthDialog(QDialog):
    """Okno dialogowe tworzenia oraz edycji ID i nazwy poziomu labiryntu."""

    def __init__(
        self,
        lab_id: str = "",
        lab_name: str = "",
        existing_ids: Optional[Set[str]] = None,
        is_new: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Nowy labirynt" if is_new else f"Edycja poziomu — {lab_id}")
        self.setMinimumWidth(360)

        layout = QFormLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        self.id_edit = QLineEdit(lab_id)
        self.id_edit.setPlaceholderText("np. LEVEL_01")
        self.name_edit = QLineEdit(lab_name)
        self.name_edit.setPlaceholderText("np. Tulgey Forest")

        layout.addRow("ID labiryntu:", self.id_edit)
        layout.addRow("Nazwa poziomu:", self.name_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

        self.existing_ids = existing_ids or set()
        self.old_id = lab_id if not is_new else None
        self.is_new = is_new

        if is_new:
            self.id_edit.setFocus()
        else:
            self.name_edit.setFocus()
            self.name_edit.selectAll()

    def _validate_and_accept(self):
        clean_id = self.id_edit.text().strip().upper()
        if not clean_id:
            QMessageBox.warning(self, "Błąd", "ID labiryntu nie może być puste.")
            self.id_edit.setFocus()
            return
        if self.is_new or clean_id != self.old_id:
            if clean_id in self.existing_ids:
                QMessageBox.warning(self, "Błąd", f"Labirynt o ID '{clean_id}' już istnieje.")
                self.id_edit.setFocus()
                return
        self.accept()

    def get_data(self) -> Tuple[str, str]:
        return self.id_edit.text().strip().upper(), self.name_edit.text().strip()


class LabyrinthsWidget(QWidget):
    screen_requested = Signal(str)  # Emituje ID klikniętego ekranu labiryntu
    preview_requested = Signal(object, int)  # Labirynt i pozycja, od której zaczyna się podgląd
    colors_changed = Signal(dict)  # Własne kolory wybranego labiryntu, po jego wyborze lub zmianie koloru
    labyrinths_changed = Signal()

    def __init__(self, project: Project, enemies_lib: Optional[EnemiesLibrary] = None,
                 parent: Optional[QWidget] = None, palette: Optional[AtariPalette] = None):
        super().__init__(parent)
        self.project = project
        self.enemies_lib = enemies_lib or EnemiesLibrary()
        self.atari_palette = palette or AtariPalette()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # 1. Górna sekcja: Lista labiryntów
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.addWidget(QLabel("<b>Labirynty:</b>"))

        self.lab_list = QListWidget()
        self.lab_list.currentItemChanged.connect(self._on_lab_selected)
        self.lab_list.itemDoubleClicked.connect(self._on_lab_double_clicked)
        top_layout.addWidget(self.lab_list)

        lab_btns_1 = QHBoxLayout()
        self.btn_new_lab = QPushButton("Nowy")
        self.btn_new_lab.clicked.connect(self._create_labyrinth)
        self.btn_rename_lab = QPushButton("Zmień nazwę")
        self.btn_rename_lab.clicked.connect(self._rename_labyrinth)
        lab_btns_1.addWidget(self.btn_new_lab)
        lab_btns_1.addWidget(self.btn_rename_lab)
        top_layout.addLayout(lab_btns_1)

        lab_btns_2 = QHBoxLayout()
        self.btn_delete_lab = QPushButton("Usuń")
        self.btn_delete_lab.clicked.connect(self._delete_labyrinth)
        self.btn_lab_up = QPushButton("▲")
        self.btn_lab_up.setToolTip("Przesuń labirynt w górę (wcześniejszy w kolejności gry)")
        self.btn_lab_up.clicked.connect(self._move_labyrinth_up)
        self.btn_lab_down = QPushButton("▼")
        self.btn_lab_down.setToolTip("Przesuń labirynt w dół (późniejszy w kolejności gry)")
        self.btn_lab_down.clicked.connect(self._move_labyrinth_down)
        lab_btns_2.addWidget(self.btn_delete_lab)
        lab_btns_2.addWidget(self.btn_lab_up)
        lab_btns_2.addWidget(self.btn_lab_down)
        top_layout.addLayout(lab_btns_2)

        self.btn_preview = QPushButton("Podgląd")
        self.btn_preview.setToolTip("Pokaż cały labirynt na pełnym ekranie (lewo/prawo: przewijanie, Esc: wyjście)")
        self.btn_preview.clicked.connect(self._request_preview)
        top_layout.addWidget(self.btn_preview)

        # Kolory wybranego labiryntu (tło jest zawsze czarne)
        colors_layout = QGridLayout()
        colors_layout.addWidget(QLabel("Kolory:"), 0, 0)
        self.color_buttons: Dict[str, QPushButton] = {}
        for column, (register, name) in enumerate(COLOR_NAMES.items(), start=1):
            button = QPushButton()
            button.setMinimumWidth(36)
            button.setToolTip(f"Kolor {name}: wybierz z palety Atari")
            button.clicked.connect(partial(self._pick_color, register))
            self.color_buttons[register] = button
            colors_layout.addWidget(button, 0, column)
        self.btn_reset_colors = QPushButton("Domyślne kolory")
        self.btn_reset_colors.setToolTip("Przywróć w tym labiryncie kolory z colors.yaml")
        self.btn_reset_colors.clicked.connect(self._reset_colors)
        colors_layout.addWidget(self.btn_reset_colors, 1, 1, 1, len(COLOR_NAMES))
        top_layout.addLayout(colors_layout)

        splitter.addWidget(top_widget)

        # 2. Dolna sekcja: Ekrany w wybranym labiryncie
        bot_widget = QWidget()
        bot_layout = QVBoxLayout(bot_widget)
        bot_layout.setContentsMargins(0, 0, 0, 0)
        bot_layout.addWidget(QLabel("<b>Ekrany w labiryncie:</b>"))

        self.screen_list = QListWidget()
        self.screen_list.itemClicked.connect(self._on_screen_clicked)
        self.screen_list.currentRowChanged.connect(self._sync_enemy_controls)
        bot_layout.addWidget(self.screen_list)

        screen_btns = QHBoxLayout()
        self.btn_add_screen = QPushButton("+ Ekran")
        self.btn_add_screen.clicked.connect(self._add_screen_to_lab)
        self.btn_rem_screen = QPushButton("- Ekran")
        self.btn_rem_screen.clicked.connect(self._remove_screen_from_lab)
        self.btn_up = QPushButton("▲")
        self.btn_up.clicked.connect(self._move_screen_up)
        self.btn_down = QPushButton("▼")
        self.btn_down.clicked.connect(self._move_screen_down)

        screen_btns.addWidget(self.btn_add_screen)
        screen_btns.addWidget(self.btn_rem_screen)
        screen_btns.addWidget(self.btn_up)
        screen_btns.addWidget(self.btn_down)
        bot_layout.addLayout(screen_btns)

        # Przeciwnik na zaznaczonej pozycji (najwyżej jeden)
        enemy_form = QFormLayout()
        self.enemy_combo = QComboBox()
        self.enemy_combo.setToolTip("Przeciwnik, który pojawi się na zaznaczonej pozycji labiryntu")
        self.enemy_combo.currentIndexChanged.connect(self._on_enemy_edited)
        self.speed_combo = QComboBox()
        self.speed_combo.setToolTip("Szybkość lotu przeciwnika z prawej do lewej")
        for speed, name in SPEED_NAMES.items():
            self.speed_combo.addItem(name, speed)
        self.speed_combo.currentIndexChanged.connect(self._on_enemy_edited)
        enemy_form.addRow("Przeciwnik:", self.enemy_combo)
        enemy_form.addRow("Szybkość:", self.speed_combo)
        bot_layout.addLayout(enemy_form)

        splitter.addWidget(bot_widget)
        layout.addWidget(splitter)

        self.refresh()

    def set_project(self, project: Project):
        self.project = project
        self.refresh()

    def refresh(self, select_id: Optional[str] = None):
        cur_lab_id = select_id
        if not cur_lab_id and self.lab_list.currentItem():
            cur_lab_id = self.lab_list.currentItem().data(Qt.ItemDataRole.UserRole)

        self.lab_list.blockSignals(True)
        self.lab_list.clear()

        selected_item = None
        for lab in self.project.labyrinths:
            label = f"{lab.id} ({lab.name})" if lab.name else lab.id
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, lab.id)
            self.lab_list.addItem(item)
            if cur_lab_id and lab.id == cur_lab_id:
                selected_item = item

        self.lab_list.blockSignals(False)

        if selected_item:
            self.lab_list.setCurrentItem(selected_item)
        elif self.lab_list.count() > 0:
            self.lab_list.setCurrentRow(0)
        else:
            self._on_lab_selected(None, None)

    def _get_current_lab(self) -> Optional[Labyrinth]:
        cur = self.lab_list.currentItem()
        if not cur:
            return None
        lab_id = cur.data(Qt.ItemDataRole.UserRole)
        return self.project.get_labyrinth(lab_id)

    def _on_lab_selected(self, current: Optional[QListWidgetItem], previous: Optional[QListWidgetItem]):
        self.screen_list.clear()
        lab = self._get_current_lab() if current else None
        if lab:
            for position, sid in enumerate(lab.screens):
                item = QListWidgetItem(self._screen_label(lab, position))
                item.setData(Qt.ItemDataRole.UserRole, sid)
                self.screen_list.addItem(item)
        self.btn_preview.setEnabled(bool(lab and lab.screens))
        self._sync_colors()
        self._sync_enemy_controls()

    def _color_value(self, lab: Optional[Labyrinth], register: str) -> int:
        return (lab.colors if lab else {}).get(register, self.atari_palette.atari_colors[register])

    def _sync_colors(self):
        """Pokazuje kolory wybranego labiryntu na przyciskach i powiadamia o nich resztę studia."""
        lab = self._get_current_lab()
        for register, button in self.color_buttons.items():
            value = self._color_value(lab, register)
            color = get_atari_rgb(value)
            text_color = "#000000" if color.lightness() > 128 else "#ffffff"
            button.setText(f"${value:02X}")
            # Własna ramka wyłącza cieniowanie przycisku, które zmieniałoby kolor
            button.setStyleSheet(f"background-color: {color.name()}; color: {text_color}; font-weight: bold; "
                                 "border: 1px solid #888; padding: 4px;")
            button.setEnabled(lab is not None)
        self.btn_reset_colors.setEnabled(bool(lab and lab.colors))
        self.colors_changed.emit(dict(lab.colors) if lab else {})

    def _pick_color(self, register: str, *_):
        lab = self._get_current_lab()
        if not lab:
            return
        current = self._color_value(lab, register)
        value, accepted = AtariColorDialog.get_color(
            initial_color=current, parent=self, title=f"{lab.name or lab.id}: kolor {COLOR_NAMES[register]}")
        value &= 0xFE       # GTIA pomija najniższy bit jasności
        if accepted and value != current:
            lab.colors[register] = value
            self._sync_colors()
            self.labyrinths_changed.emit()

    def _reset_colors(self):
        lab = self._get_current_lab()
        if lab and lab.colors:
            lab.colors.clear()
            self._sync_colors()
            self.labyrinths_changed.emit()

    def _screen_label(self, lab: Labyrinth, position: int) -> str:
        sid, enemy = lab.screens[position], lab.enemies[position]
        if not enemy:
            return sid
        return f"{sid} — {self.enemies_lib.name_of(enemy.enemy)}, {SPEED_NAMES[enemy.speed]}"

    def _current_position(self) -> Tuple[Optional[Labyrinth], int]:
        lab, row = self._get_current_lab(), self.screen_list.currentRow()
        return (lab, row) if lab and 0 <= row < len(lab.screens) else (None, -1)

    def _sync_enemy_controls(self, *_):
        """Pokazuje w kontrolkach przeciwnika z zaznaczonej pozycji."""
        lab, row = self._current_position()
        enemy = lab.enemies[row] if lab else None

        self.enemy_combo.blockSignals(True)
        self.speed_combo.blockSignals(True)
        self.enemy_combo.clear()
        self.enemy_combo.addItem("brak", None)
        for enemy_id, name in self.enemies_lib.names.items():
            self.enemy_combo.addItem(name, enemy_id)
        if enemy:
            if enemy.enemy not in self.enemies_lib.names:
                self.enemy_combo.addItem(self.enemies_lib.name_of(enemy.enemy), enemy.enemy)
            self.enemy_combo.setCurrentIndex(self.enemy_combo.findData(enemy.enemy))
        self.speed_combo.setCurrentIndex(self.speed_combo.findData(enemy.speed if enemy else "medium"))
        self.enemy_combo.setEnabled(lab is not None)
        self.speed_combo.setEnabled(enemy is not None)
        self.enemy_combo.blockSignals(False)
        self.speed_combo.blockSignals(False)

    def _on_enemy_edited(self, *_):
        lab, row = self._current_position()
        if not lab:
            return
        enemy_id = self.enemy_combo.currentData()
        lab.set_enemy(row, None if enemy_id is None else EnemyAssignment(enemy_id, self.speed_combo.currentData()))
        self.screen_list.item(row).setText(self._screen_label(lab, row))
        self._sync_enemy_controls()
        self.labyrinths_changed.emit()

    def _request_preview(self):
        lab = self._get_current_lab()
        if lab and lab.screens:
            self.preview_requested.emit(lab, max(0, self.screen_list.currentRow()))

    def _on_lab_double_clicked(self, item: QListWidgetItem):
        self._rename_labyrinth()

    def _on_screen_clicked(self, item: QListWidgetItem):
        sid = item.data(Qt.ItemDataRole.UserRole)
        if sid:
            self.screen_requested.emit(sid)

    def _create_labyrinth(self):
        existing_ids = {l.id for l in self.project.labyrinths}
        dlg = LabyrinthDialog(existing_ids=existing_ids, is_new=True, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            clean_id, name = dlg.get_data()
            new_lab = Labyrinth(id=clean_id, name=name, screens=[])
            self.project.labyrinths.append(new_lab)
            self.refresh(select_id=clean_id)
            self.labyrinths_changed.emit()

    def _rename_labyrinth(self):
        lab = self._get_current_lab()
        if not lab:
            QMessageBox.information(self, "Informacja", "Najpierw wybierz labirynt z listy.")
            return
        existing_ids = {l.id for l in self.project.labyrinths}
        dlg = LabyrinthDialog(
            lab_id=lab.id,
            lab_name=lab.name,
            existing_ids=existing_ids,
            is_new=False,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            clean_id, name = dlg.get_data()
            if clean_id != lab.id or name != lab.name:
                lab.id = clean_id
                lab.name = name
                self.refresh(select_id=clean_id)
                self.labyrinths_changed.emit()

    def _delete_labyrinth(self):
        lab = self._get_current_lab()
        if not lab:
            return
        resp = QMessageBox.question(
            self, "Usuń labirynt",
            f"Czy na pewno usunąć labirynt '{lab.id}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if resp == QMessageBox.StandardButton.Yes:
            self.project.labyrinths.remove(lab)
            self.refresh()
            self.labyrinths_changed.emit()

    def _move_labyrinth_up(self):
        row = self.lab_list.currentRow()
        if 0 < row < len(self.project.labyrinths):
            cur_lab_id = self.project.labyrinths[row].id
            self.project.labyrinths[row - 1], self.project.labyrinths[row] = (
                self.project.labyrinths[row],
                self.project.labyrinths[row - 1],
            )
            self.refresh(select_id=cur_lab_id)
            self.labyrinths_changed.emit()

    def _move_labyrinth_down(self):
        row = self.lab_list.currentRow()
        if 0 <= row < len(self.project.labyrinths) - 1:
            cur_lab_id = self.project.labyrinths[row].id
            self.project.labyrinths[row], self.project.labyrinths[row + 1] = (
                self.project.labyrinths[row + 1],
                self.project.labyrinths[row],
            )
            self.refresh(select_id=cur_lab_id)
            self.labyrinths_changed.emit()

    def _add_screen_to_lab(self):
        lab = self._get_current_lab()
        if not lab:
            QMessageBox.information(self, "Informacja", "Najpierw wybierz lub utwórz labirynt.")
            return

        all_screen_ids = [s.id for s in self.project.screens]
        if not all_screen_ids:
            QMessageBox.information(self, "Informacja", "Brak dostępnych ekranów w projekcie.")
            return

        chosen_id, ok = QInputDialog.getItem(
            self, "Dodaj ekran do labiryntu",
            "Wybierz ekran:", all_screen_ids, 0, False
        )
        if ok and chosen_id:
            lab.add_screen(chosen_id)
            self._on_lab_selected(self.lab_list.currentItem(), None)
            self.labyrinths_changed.emit()

    def _remove_screen_from_lab(self):
        lab = self._get_current_lab()
        cur_row = self.screen_list.currentRow()
        if lab and 0 <= cur_row < len(lab.screens):
            lab.remove_screen_at(cur_row)
            self._on_lab_selected(self.lab_list.currentItem(), None)
            self.labyrinths_changed.emit()

    def _move_screen_up(self):
        lab = self._get_current_lab()
        row = self.screen_list.currentRow()
        if lab and row > 0:
            lab.swap_screens(row - 1, row)
            self._on_lab_selected(self.lab_list.currentItem(), None)
            self.screen_list.setCurrentRow(row - 1)
            self.labyrinths_changed.emit()

    def _move_screen_down(self):
        lab = self._get_current_lab()
        row = self.screen_list.currentRow()
        if lab and 0 <= row < len(lab.screens) - 1:
            lab.swap_screens(row, row + 1)
            self._on_lab_selected(self.lab_list.currentItem(), None)
            self.screen_list.setCurrentRow(row + 1)
            self.labyrinths_changed.emit()
