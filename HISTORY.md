# Project History & Changelog

<!-- AGENT INSTRUCTIONS: Always prepend new entries directly below this comment block. Always use relative paths (relative to project root, e.g., scenes/game.asm), never absolute file:/// URIs. Use the exact format: `## [YYYY-MM-DD] - Feature/Fix Title` -->

## [2026-12-24] - Przeciwnicy na wysokości smoka

- **Silnik gry**:
  - [engine/enemy.asm](engine/enemy.asm): Ptak wlatuje na wysokości smoka zamiast na losowej. Wysokość jest ustalana raz, w chwili wlotu, i ptak leci dalej prosto. Przy krawędziach mieści się w polu gry.
- **Testy automatyczne**:
  - [tests/test_enemies.py](tests/test_enemies.py): Wysokość ptaka dla każdej pozycji smoka i stały tor lotu, gdy smok się rusza.
- **Dokumentacja**:
  - [README.md](README.md): Opis przeciwników.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 523/523 zakończone sukcesem.


## [2026-12-23] - Kolory osobno dla każdego labiryntu

- **Labirynt Studio**:
  - [labirynt_studio/ui/labyrinths_widget.py](labirynt_studio/ui/labyrinths_widget.py): Cztery przyciski ustawiają kolory PF0–PF3 wybranego labiryntu z palety Atari. „Domyślne kolory” przywraca kolory z [world/colors.yaml](world/colors.yaml). Tło jest zawsze czarne.
  - [labirynt_studio/rendering/palette.py](labirynt_studio/rendering/palette.py): Edytowany ekran, lista obiektów i podgląd są rysowane w kolorach wybranego labiryntu, tą samą paletą PAL co w Sprite Studio. Domyślne kolory wyglądają przez to ciemniej niż dotąd, tak jak w grze.
  - [labirynt_studio/io/project_io.py](labirynt_studio/io/project_io.py): Kolory są zapisywane w polu `colors` labiryntu. Projekty bez tego pola działają jak dotąd.
- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm), [engine/level_name.asm](engine/level_name.asm): `set_level_colors` ustawia kolory bieżącego poziomu na początku gry i przy każdym starcie lotu. Zastępuje dwie kopie tego samego kodu.
  - [scripts/labirynt_builder.py](scripts/labirynt_builder.py): Tablice `labyrinths_color_pf0`..`pf3` z kolorami każdego labiryntu.
- **Testy automatyczne**:
  - [tests/test_labyrinth_colors.py](tests/test_labyrinth_colors.py): Zapis i odczyt, wybór koloru w studiu, tablice i kolory każdego poziomu w grze.
- **Dokumentacja**:
  - [README.md](README.md), [docs/labirynt_studio.md](docs/labirynt_studio.md): Opis kolorów labiryntu.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 520/520 zakończone sukcesem.
  - Emulator atari800: pierwszy poziom ze zmienionymi kolorami wyświetla je poprawnie.


## [2026-12-23] - Podgląd całego labiryntu w Labirynt Studio

- **Labirynt Studio**:
  - [labirynt_studio/ui/labyrinth_preview.py](labirynt_studio/ui/labyrinth_preview.py): Przycisk „Podgląd” pod listą labiryntów pokazuje cały labirynt na pełnym ekranie. Klawisze lewo/prawo przewijają, Esc zamyka. Podgląd zaczyna się od zaznaczonego ekranu.
  - [labirynt_studio/ui/labyrinths_widget.py](labirynt_studio/ui/labyrinths_widget.py), [labirynt_studio/ui/screens_widget.py](labirynt_studio/ui/screens_widget.py): Kliknięcie ekranu na liście „Ekrany w labiryncie” wybiera go na liście „Ekrany” i otwiera do edycji. Wcześniej otwierało go dopiero podwójne kliknięcie, a lista „Ekrany” się nie zmieniała.
  - [labirynt_studio/rendering/renderer.py](labirynt_studio/rendering/renderer.py): `render_screen_image` rysuje ekran tak jak gra. Puste kafle obiektów są przezroczyste.
- **Testy automatyczne**:
  - [tests/test_labyrinth_preview.py](tests/test_labyrinth_preview.py): Zgodność obrazu z kaflami, które rysuje gra, przewijanie, zamykanie i wybór ekranu.
- **Dokumentacja**:
  - [README.md](README.md): Opis podglądu i wyboru ekranu.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 506/506 zakończone sukcesem.


## [2026-12-23] - Zwolnienia i zawieszenia przy zianiu ogniem

- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm): `vblank_game` zaznacza trwającą logikę rozgrywki w `vbi_busy`. Gdy przerwanie trwa dłużej niż ramkę, następne odświeża tylko rejestry obrazu. Wcześniej zaczynało przeglądanie obiektów od nowa na tych samych zmiennych, co mogło zawiesić grę.
  - [engine/flame_collision.asm](engine/flame_collision.asm): `check_single_screen_flame` najpierw odrzuca obiekty spoza wysokości płomienia, a flagę zniszczenia sprawdza na końcu. Indeks kafla w pętlach płomienia i kasowania jest zwiększany, a nie mnożony dla każdej komórki.
- **Testy automatyczne**:
  - [tests/test_fire_vbi_overrun.py](tests/test_fire_vbi_overrun.py): Zagnieżdżone przerwanie nie rusza trwającego przeglądania, a przeglądanie bez trafienia mieści się w połowie czasu ramki na każdym levelu.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 496/496 zakończone sukcesem.
  - Emulator atari800, 80 przelotów na level z ogniem: najdłuższy zastój 2 ramki, żadnego zawieszenia (wcześniej zawieszenia na levelach 3, 4 i 5).


## [2026-12-23] - Proporcje ANTIC 5 w Labirynt Studio

- **Labirynt Studio**:
  - [labirynt_studio/rendering/renderer.py](labirynt_studio/rendering/renderer.py): Ekrany i obiekty są rysowane w proporcjach ANTIC 5, tak jak w grze. Każda linia znaku zajmuje dwie linie obrazu, więc piksele są kwadratowe, a nie dwa razy szersze niż wyższe.
  - [labirynt_studio/ui/main_window.py](labirynt_studio/ui/main_window.py), [labirynt_studio/ui/canvas_view.py](labirynt_studio/ui/canvas_view.py): Domyślne powiększenie to 3× zamiast 4×, żeby cała wysokość ekranu mieściła się w oknie. Rozmiary na liście powiększeń są wyliczane.
  - [labirynt_studio/ui/palette_widget.py](labirynt_studio/ui/palette_widget.py): Podgląd obiektu dobiera powiększenie tak, żeby cały obiekt mieścił się w ramce.
- **Testy automatyczne**:
  - [tests/test_studio_antic5.py](tests/test_studio_antic5.py): Proporcje, położenie kafli, pozycja myszy i podgląd obiektu. Wymiary w [tests/test_loaders.py](tests/test_loaders.py) odpowiadają ANTIC 5.
- **Dokumentacja**:
  - [README.md](README.md): Opis proporcji podglądu.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 490/490 zakończone sukcesem.


## [2026-12-22] - Przeciwnicy w grze

- **Silnik gry**:
  - [engine/enemy.asm](engine/enemy.asm): Ptaki lecą z prawej do lewej na losowej wysokości (gracze PMG 2 i 3, dwa kolory). Ptak wlatuje, gdy ekran z jego pozycji wypełni obraz. Leci szybciej od przewijanego świata o 0,875, 1,25 albo 2 takty koloru na ramkę, więc znika, zanim pojawi się następny.
  - [engine/enemy.asm](engine/enemy.asm): Pierwsze dotknięcie ptaka to kraksa. Trafiony ogniem ptak daje 5 punktów, staje się nieszkodliwy i gaśnie.
  - [scenes/game.asm](scenes/game.asm): Kontakty graczy i pocisków są odczytywane na początku VBI, dlatego `dli_game_bottom` nie kasuje już rejestrów kolizji.
  - [main.asm](main.asm): Kod i grafika przeciwników leżą za odtwarzaczem muzyki, z kontrolą przekroczenia `STUB_VRAM`.
- **Narzędzia**:
  - [scripts/compile_sprites.py](scripts/compile_sprites.py): Opcja `--all` kompiluje wszystkie sprite'y z pliku do wspólnych tablic.
  - [scripts/labirynt_builder.py](scripts/labirynt_builder.py): Tablica przeciwników dla pozycji w labiryntach. Nieznany przeciwnik przerywa budowanie z komunikatem.
  - [Makefile](Makefile): Reguła dla `gen/enemy_sprites.asm`.
- **Testy automatyczne**:
  - [tests/test_enemies.py](tests/test_enemies.py): Dane, lot przy różnych szybkościach przewijania, wysokość, rysowanie, kontakt ze smokiem i ogniem, powrót po utracie życia.
- **Dokumentacja**:
  - [README.md](README.md): Opis przeciwników.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem (plik XEX: 38 213 B).
  - Pełny zestaw testów: 485/485 zakończone sukcesem.
  - Emulator atari800 (PAL) z ptakami na wszystkich pozycjach pierwszego labiryntu: sprawdzone zderzenie, zestrzelenie i losowa wysokość.


## [2026-12-22] - Przeciwnicy w Labirynt Studio

- **Labirynt Studio**:
  - [labirynt_studio/ui/labyrinths_widget.py](labirynt_studio/ui/labyrinths_widget.py): Pod listą „Ekrany w labiryncie” można przypisać do zaznaczonej pozycji przeciwnika i jego szybkość (wolno, średnio, szybko). Lista pokazuje przypisanie przy nazwie ekranu.
  - [labirynt_studio/model/models.py](labirynt_studio/model/models.py): Przeciwnik należy do pozycji w labiryncie i przesuwa się razem z ekranem. Ten sam ekran może mieć w różnych miejscach różnych przeciwników.
  - [labirynt_studio/io/enemies_loader.py](labirynt_studio/io/enemies_loader.py): Lista przeciwników pochodzi z [sprites/enemies-2bit.sprite.json](sprites/enemies-2bit.sprite.json). Ścieżkę można zmienić w oknie „Konfiguruj zasoby” lub opcją `--enemies`.
  - [labirynt_studio/io/project_io.py](labirynt_studio/io/project_io.py): Zapis w labiryncie jako `enemies` z polami `position`, `enemy` i `speed`. Lista `screens` zachowuje dotychczasowy format.
  - [labirynt_studio/validation/validator.py](labirynt_studio/validation/validator.py): Błąd, gdy przypisanego przeciwnika nie ma w pliku sprite'ów.
  - [labirynt_studio/ui/main_window.py](labirynt_studio/ui/main_window.py): Usunięcie lub zmiana nazwy ekranu od razu odświeża listę ekranów w labiryncie.
- **Testy automatyczne**:
  - [tests/test_labyrinth_enemies.py](tests/test_labyrinth_enemies.py): Model, zapis i odczyt, walidacja oraz kontrolki.
- **Dokumentacja**:
  - [README.md](README.md): Opis przypisywania przeciwników.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem. Gra jeszcze nie używa przeciwników.
  - Pełny zestaw testów: 456/456 zakończone sukcesem.


## [2026-12-22] - Kolorowy ogień smoka

- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm): Płomień jest żółty przy pysku, dalej pomarańczowy z czerwonymi brzegami. Przerwanie `dli_fire_row` zmienia `COLPF3` w trakcie linii i zaraz za płomieniem przywraca kolor pola gry, więc niebieskie obiekty zachowują swój kolor. Kolory są w tablicach `pal_fire_left` i `pal_fire_right`.
  - Przerwania w rzędach pola akcji są włączone tylko wtedy, gdy smok zieje ogniem. Sprite'y 2 i 3 pozostają wolne.
  - `render_fire` nie zeruje już `fire_prev_y` podczas przesuwania płomienia, bo tę zmienną czytają przerwania.
  - [zeropage.asm](zeropage.asm): Nowa zmienna `FIRE_LINES`.
- **Testy automatyczne**:
  - [tests/test_fire_colors.py](tests/test_fire_colors.py): Kolory na każdej możliwej wysokości płomienia, przywracanie koloru pola gry i łańcuch przerwań DLI.
- **Dokumentacja**:
  - [README.md](README.md): Opis kolorowania ognia.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (37 345 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 439/439 zakończone sukcesem.
  - Emulator atari800 (PAL, XL): kolory i dolny pasek statusu sprawdzone przy górnej i dolnej krawędzi pola gry oraz w środku.


## [2026-12-22] - Ogień smoka z hot spotów klatek

- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm): `render_fire` zaczyna płomień przy hot spocie wyświetlanej klatki smoka, zamiast na stałej wysokości `dragon_y + 10`. Punkty ustawia się w Sprite Studio.
  - [engine/flame_collision.asm](engine/flame_collision.asm): Trafienia liczone są z miejsca, w którym płomień został narysowany (`fire_prev_y`, `cur_hposm0`), więc zawsze zgadzają się z obrazem. Stałą `FLAME_COL_MIN` zastąpiła zmienna `fc_flame_col_min`.
- **Narzędzia**:
  - [scripts/compile_sprites.py](scripts/compile_sprites.py): Tablice `dragon_frame_hotspot_x` i `dragon_frame_hotspot_y` z pliku sprajta. Punkt poza klatką albo ustawiony tylko w części klatek przerywa kompilację i komunikat podaje numer klatki.
- **Testy automatyczne**:
  - [tests/test_fire_hotspot.py](tests/test_fire_hotspot.py): Kompilacja punktów, położenie ognia w każdej klatce oraz zgodność trafień z obrazem.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py), [tests/test_flight_collisions.py](tests/test_flight_collisions.py): Położenie płomienia ustawia wspólna funkcja `show_flame` z [tests/flight_sim.py](tests/flight_sim.py).
- **Dokumentacja**:
  - [README.md](README.md): Hot spot smoka wyznacza początek ognia.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (37 019 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 434/434 zakończone sukcesem.
  - Emulator atari800 (PAL, XL): ogień wychodzi z pyska smoka w różnych klatkach animacji.


## [2026-12-22] - Hot spoty klatek w Sprite Studio

- **Sprite Studio**:
  - [sprite_studio/widgets/pixel_editor.py](sprite_studio/widgets/pixel_editor.py): Przycisk „Hot Spot (H)” pozwala zaznaczyć w każdej klatce jeden piksel, np. początek ognia smoka. Lewy przycisk myszy ustawia punkt, prawy usuwa.
  - [sprite_studio/main.py](sprite_studio/main.py): Zmiany można cofać, a odbicie, przesunięcie i zmiana wysokości klatki przenoszą punkt razem z obrazem.
  - [sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py): Klatki z ustawionym punktem mają na osi czasu znak ⌖.
  - [sprite_studio/io.py](sprite_studio/io.py), [sprite_studio/validation.py](sprite_studio/validation.py): Punkt zapisuje się w klatce jako `"hotspot": {"x", "y"}`. Pliki bez hot spotów zachowują dotychczasowy format.
- **Testy automatyczne**:
  - [tests/test_sprite_hotspot.py](tests/test_sprite_hotspot.py): Zapis, odczyt, walidacja, edycja i operacje na klatkach.
- **Dokumentacja**:
  - [README.md](README.md): Opis hot spotów.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 426/426 zakończone sukcesem.


## [2026-12-22] - Dwukolorowy smok z dwóch sprajtów

- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm): Smok składa się z nałożonych Player 0 i Player 1. `render_dragon` kopiuje obie warstwy klatki, a wysokość pochodzi z `DRAGON_SPRITE_H` zamiast stałej 26.
  - Nowa stała `PRIOR_ACTION` (`$31`) włącza bit 5 `PRIOR`, więc nakładające się piksele pokazują OR obu kolorów (`$54` i `$58` dają `$5C`).
  - Oba kolory (`pal_action_dragon`, `pal_action_dragon2`) wygaszają się po śmierci według tablic `dragon_fade_1` i `dragon_fade_2`.
  - [engine/flame_collision.asm](engine/flame_collision.asm): Kolizje uwzględniają piksele obu sprajtów (`P0PF | P1PF` oraz oba bufory).
- **Narzędzia**:
  - [scripts/compile_sprites.py](scripts/compile_sprites.py): Obsługa sprajtów 4-kolorowych: dwie warstwy na klatkę oraz stałe `DRAGON_COLOR_1` i `DRAGON_COLOR_2` z pliku sprajta.
  - [Makefile](Makefile): Smok powstaje z [sprites/jabberwocky-2bit.sprite.json](sprites/jabberwocky-2bit.sprite.json). Poprzedni `sprites/jabberwocky.json` pozostaje w repozytorium, ale nie trafia do gry.
  - [sprite_studio/atari_colors.py](sprite_studio/atari_colors.py): Paleta i mieszanie kolorów wydzielone z [sprite_studio/palette.py](sprite_studio/palette.py), aby portal mógł z nich korzystać bez PySide6.
  - [scripts/export_portal_data.py](scripts/export_portal_data.py), [website/src/pages/gallery.astro](website/src/pages/gallery.astro): Galeria portalu pokazuje smoka w kolorach z gry.
- **Testy automatyczne**:
  - [tests/test_dragon_two_players.py](tests/test_dragon_two_players.py): Podział na warstwy, rysowanie, kolory, kolizje i wygaszanie.
  - [tests/flight_sim.py](tests/flight_sim.py): Symulacja lotu widzi piksele obu sprajtów.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 959 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 407/407 zakończone sukcesem.
  - `astro check` i `astro build`: bez błędów.
  - Emulator atari800 (PAL, XL): lot, zianie ogniem, kraksa i odrodzenie działają, a kolory na ekranie to `$54`, `$58` i `$5C`.


## [2026-12-22] - Mapowanie kolorów i podgląd Atari przy imporcie w Sprite Studio

- **Sprite Studio**:
  - [sprite_studio/widgets/import_dialog.py](sprite_studio/widgets/import_dialog.py): Dla indeksowanego obrazka do 4 kolorów okno importu pozwala wybrać bity (pierwszy i drugi sprajt) dla każdego indeksu. Domyślnie 0→00, 1→01, 2→10, 3→11; wcześniej indeks 1 trafiał do pierwszego sprajta, a 2 do drugiego.
  - Nowe pole „Preview in Atari colors” włącza podgląd w kolorach Atari. Kolory obu sprajtów są wstępnie dobrane z palety PNG i można je zmienić, a kolor nakładania wynika z OR, jak w GTIA.
  - [sprite_studio/main.py](sprite_studio/main.py): Przy włączonym podglądzie import zapisuje oba kolory w sprajcie; cofnięcie przywraca poprzednie.
  - [sprite_studio/image_import.py](sprite_studio/image_import.py): Skalowanie takiego obrazka zachowuje indeksy zamiast przeliczać je na jasność.
  - [sprite_studio/palette.py](sprite_studio/palette.py): Paleta studia miała odwróconą kolejność odcieni (np. `$C4` było fioletowe zamiast zielonego). Teraz zawiera kolory PAL zmierzone w emulatorze atari800. Wartości zapisane w plikach sprajtów się nie zmieniły.
- **Testy automatyczne**:
  - [tests/test_image_import.py](tests/test_image_import.py), [tests/test_sprite_palette.py](tests/test_sprite_palette.py): Mapowanie, skalowanie, okno importu, zapis i cofanie kolorów oraz paleta.
- **Dokumentacja**:
  - [README.md](README.md): Opis importu indeksowanych PNG.
- **Weryfikacja**:
  - `make all`: zakończone sukcesem.
  - Pełny zestaw testów: 397/397 zakończone sukcesem.


## [2026-12-22] - Porządki w kodzie i niewidoczna przebudowa poziomu

- **Silnik gry**:
  - [scenes/game.asm](scenes/game.asm): Nowa procedura `blank_display` wygasza obraz przed przebudową planszy po kraksie i przy przejściu na kolejny poziom. Wcześniej przez ok. 3 klatki widać było do połowy narysowaną planszę.
  - Usunięto nieużywany kod: `shift_vram_left`, `restore_all_secrets`, `start_secret_sound`, `increase_energy_100`, zmienne po podwójnym buforze (`active_vram_buf`, `vram_swap_pending`, `vram_hi_tbl`) oraz stare aliasy, w tym `BLOCKING_VRAM` i `GAME_ACTION_VRAM_B`.
  - Poprawiono komentarze z nieaktualnymi adresami pamięci.
- **Narzędzia**:
  - [scripts/labirynt_builder.py](scripts/labirynt_builder.py): Ekrany dla portalu powstają tak jak w silniku: puste kafle są przezroczyste, a obiekt ucięty na prawej krawędzi zachowuje układ wierszy. Obecne 35 ekranów wygląda tak samo jak wcześniej.
  - Usunięto 90 nieużywanych importów i zbędnych f-stringów w narzędziach i testach oraz dodano brakujący import `Optional`.
- **Testy automatyczne**:
  - [tests/test_level_rebuild.py](tests/test_level_rebuild.py): Plansza zmienia się tylko przy wygaszonym obrazie, a wszystkie ekrany z Pythona są identyczne z ekranami silnika.
  - [tests/test_labirynt_builder.py](tests/test_labirynt_builder.py): Przezroczystość i przycinanie kafli.
- **Dokumentacja**:
  - [README.md](README.md), [.agents/rules/02-asm-6502-rules.md](.agents/rules/02-asm-6502-rules.md): Zaktualizowano stronę zerową, listę skryptów i opis testów.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 739 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 367/367 zakończone sukcesem.
  - Emulator atari800 (PAL, XL): start gry, lot, kraksa i odrodzenie smoka działają.


## [2026-12-22] - Płynne przewijanie przy zmianie ekranów

- **Silnik przewijania**:
  - [scenes/game.asm](scenes/game.asm): Kolejny ekran powstaje pasami po 4 kolumny na klatkę (`BAKE_STRIP_COLS`, nowa procedura `bake_strip`), a nie w całości w jednej klatce. Pasy idą od lewej, więc są gotowe przed kolumnami wsuwanymi na planszę, także przy największej prędkości. Rozwiązanie nie potrzebuje dodatkowego bufora.
  - Wspólny indeks dla danych kafelków i obu buforów skrócił rysowanie, więc przygotowanie poziomu też trwa krócej.
- **Testy automatyczne**:
  - [tests/test_smooth_scrolling.py](tests/test_smooth_scrolling.py): Przelot przez każdy poziom przy prędkości 1 i 3: żadna klatka nie przekracza budżetu PAL, a każda wsunięta kolumna zgadza się z danymi świata.
  - [tests/test_scrolling.py](tests/test_scrolling.py): Test odroczonego wypiekania wykonuje teraz wszystkie pasy.
- **Dokumentacja**:
  - [README.md](README.md): Zaktualizowano opis wypiekania ekranu.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 754 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 363/363 zakończone sukcesem.
  - Symulacja 30 przelotów (26 622 klatki): klatki dłuższe niż budżet PAL (ok. 23 000 cykli) 180 → 1, najdłuższa praca pętli głównej przy zmianie ekranu 46 827 → 14 460 cykli. Jedyna pozostała wypada przy zebraniu sekretu w czasie wypiekania (23 310 cykli).
  - Emulator atari800 (PAL, XL): start gry, lot, kraksa i odrodzenie smoka działają.


## [2026-12-21] - Pełne testy przy każdym pull requeście

- **Potoki CI/CD**:
  - [.github/workflows/tests.yml](.github/workflows/tests.yml): Nowy workflow buduje grę i uruchamia cały zestaw testów (`make all`, `make test`) dla każdego pull requesta do `main`. Wcześniej pull request sprawdzał tylko dane portalu, a pełne testy szły dopiero po merge'u, w trakcie wydania. Nowy push do tego samego pull requesta przerywa poprzedni przebieg.
- **Weryfikacja**:
  - Workflow uruchamia się na pull requeście, który go dodaje.


## [2026-12-21] - Kolizje zgodne z obrazem i koniec niewidzialnych przeszkód

- **Kolizje smoka**:
  - [engine/flame_collision.asm](engine/flame_collision.asm): `check_dragon_blocking_collision` porównuje piksele smoka (bufor Player 0) z pikselami znaków obiektów blokujących w kolumnach 7–9, dla pozycji przewijania z właśnie wyświetlonej klatki. Wcześniej wystarczała flaga blokowania w pobliżu smoka, więc zabijał też kontakt z dekoracją stojącą obok przeszkody.
  - [scenes/game.asm](scenes/game.asm): Karencja 5 klatek zastąpiona dystansem przewijania (`DRAGON_GRACE_DISTANCE`): 5 klatek przy prędkości przelotowej, 3 przy prędkości 2, 2 przy maksymalnej. Kontakt z dekoracją już jej nie zużywa.
  - [main.asm](main.asm): Nowa stała `ACTION_TOP_SCANLINE = 42`. Wiersze kolizji smoka, sekretów i płomienia były liczone od linii 34, czyli o 8 linii za wysoko.
- **Zniszczone i zebrane obiekty**:
  - [engine/flame_collision.asm](engine/flame_collision.asm): Spalony obiekt znika także z buforów przygotowanych ekranów, więc jego dalsze kolumny nie wjeżdżają już jako niewidzialna przeszkoda.
  - Flagi `screen_obj_destroyed` powiększone z 32 do 64 ekranów (512 B, [main.asm](main.asm)). Ekrany VILLAGE_06–VILLAGE_08 współdzieliły flagi z innymi ekranami. Asemblacja zgłasza błąd, gdy ekranów jest za dużo.
- **Stabilność**:
  - [scenes/game.asm](scenes/game.asm): `vblank_game` zachowuje `ZP_TMP`, a obsługa płomienia `PTR_BLK`, z których korzysta przerwana pętla główna.
  - [zeropage.asm](zeropage.asm): Wskaźniki `PTR_GLYPH7`–`PTR_GLYPH9` (`$8A–$8F`), używane tylko w VBI; dopisane też w [scripts/export_portal_data.py](scripts/export_portal_data.py).
- **Testy automatyczne**:
  - [tests/flight_sim.py](tests/flight_sim.py), [tests/test_flight_collisions.py](tests/test_flight_collisions.py): Symulacja całych przelotów z modelem pikselowym GTIA; decyzja silnika musi zgadzać się z obrazem.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py), [tests/test_secret_collision.py](tests/test_secret_collision.py), [tests/test_status_bar.py](tests/test_status_bar.py): Pozycje przeliczone na linię 42, a testy kraks rysują smoka i kafelek, bo sama flaga blokowania już nie wystarcza.
- **Dokumentacja**:
  - [README.md](README.md): Zaktualizowano opis detekcji kolizji.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 667 B) i aktualizacja [docs/memory_map.txt](docs/memory_map.txt).
  - Pełny zestaw testów: 352/352 zakończone sukcesem.
  - Symulacja 80 przelotów na każdą prędkość (1 / 1,5 / 2 / 3): fałszywe kraksy 247 / 211 / 135 / 96 → 0; przeoczone wyraźne trafienia 4% / 11% / 24% / 46% → 2% / 4% / 2% / 2%.
  - Koszt sprawdzenia kolizji w VBI: najwyżej 3295 cykli, średni koszt klatki wzrósł z 3850 do 4322 cykli.
  - Emulator atari800 (PAL, XL): start gry, lot, kraksa i odrodzenie smoka działają.


## [2026-11-08] - Aktualizacja rozmieszczenia obiektów w świecie gry

- **Świat i poziomy gry**:
  - [world/project.yaml](world/project.yaml): Zaktualizowano pozycje obiektów na ekranach leśnych (m.in. FOREST_02, FOREST_03, FOREST_05, FOREST_06, FOREST_07, FOREST_11, FOREST_12, FOREST_14), poprawiając balans przeszkód i płynność przelotu smoka.
- **Portal i raporty**:
  - Zaktualizowano raporty JSON w [reports/portal/](reports/portal/) oraz dane portalu w [website/src/data/](website/src/data/) dla zsynchronizowania wizualizacji World Explorer.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 152 B) i aktualizacja mapy pamięci w [docs/memory_map.txt](docs/memory_map.txt).
  - `make test`: 222/222 testów zakończonych sukcesem (100% passed).
  - `make portal_data`: pomyślne wygenerowanie 9 zwalidowanych raportów JSON.


## [2026-11-08] - Zwiększenie odporności potoków CI/CD i uniezależnienie instalacji zależności od GitHub Releases

- **Zależności projektu**:
  - [requirements.txt](requirements.txt): Zmieniono źródło `atari-image-converter` z bezpośredniego linku do pliku `.whl` w wydaniach GitHub na instalację z repozytorium Git (`git+https://github.com/grzes71/py-image-converter.git@v0.3.0`), eliminując podatność na błędy HTTP 504 Gateway Time-out podczas globalnych awarii proxy GitHub Releases.
- **Potoki CI/CD i automatyzacja wydań**:
  - [.github/workflows/release.yml](.github/workflows/release.yml):
    - Wdrożono pętlę ponawiania w PowerShell (3 próby, 10s odstępu) dla kroku `Install Python dependencies` (`pip install`).
    - Dodano mechanizm retry dla instalacji GNU Make przez Chocolatey.
    - Dodano flagi `--retry 3 --retry-delay 5` do pobierania `mads.exe` przez `curl.exe`.
    - Dodano pętlę retry z automatycznym `git pull --rebase` dla kroku `Commit & Push updated scroll.txt to main`.
  - [.github/workflows/portal-deploy.yml](.github/workflows/portal-deploy.yml):
    - Wdrożono pętle ponawiania w PowerShell dla kroków instalacji zależności Pythona, instalacji GNU Make przez Chocolatey oraz instalacji zależności Node (`npm ci`).
    - Dodano flagi `--retry 3 --retry-delay 5` do pobierania `mads.exe`.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` i weryfikacja mapy pamięci w [docs/memory_map.txt](docs/memory_map.txt).
  - `make test`: 222/222 testów zakończonych sukcesem (100% passed).
  - `pip install --dry-run -r requirements.txt`: pomyślna walidacja pobierania pakietu `atari-image-converter` przez Git/HTTPS.


## [2026-11-08] - Aktualizacja i synchronizacja dokumentacji projektu (README.md) z bieżącą architekturą

- **Dokumentacja projektu**:
  - [README.md](README.md): Zaktualizowano i zsynchronizowano pełną dokumentację techniczną z aktualnym stanem architektury silnika i narzędzi:
    - Zastąpiono nieaktualne wzmianki o podwójnym buforowaniu VRAM (`GAME_ACTION_VRAM` / `GAME_ACTION_VRAM_B`) opisem bufora kołowego akcji 11×96 B (Mirror Ring Buffer `$6000–$641F`) ze sprzętowym `HSCROL` ($D404) oraz niezależnymi wskaźnikami LMS dla każdego wiersza w Display Liście.
    - Zastąpiono przestarzałą siatkę `BLOCKING_VRAM ($6350)` opisem mechanizmu filtrowania kolizji (debounce 1-klatkowej karencji) oraz detekcji obiektów interaktywnych w 7. kolumnie.
    - Uzupełniono specyfikację podsystemu audio POKEY o odtwarzacz CMC (relokowany do `$9A00`) oraz ekstrakcję kontenera SAP Andrzeja Kidaja (`$9000`).
    - Dodano link i opis oficjalnego portalu gry: `https://grzes71.github.io/jabberwocky/` (Astro 4, Tailwind CSS, potok GitHub Pages).
    - Rozszerzono strukturę drzewa katalogów o `music/`, `reports/`, `website/` oraz nowe narzędzia: [scripts/extract_sap.py](scripts/extract_sap.py) i [scripts/export_portal_data.py](scripts/export_portal_data.py).
    - Zaktualizowano tabelę celów Makefile o `make portal_data`.
    - Uaktualniono opis testów automatycznych, odzwierciedlając testy ekstraktora SAP i telemetrii portalu.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 152 B) i walidacja mapy pamięci w [docs/memory_map.txt](docs/memory_map.txt).
  - `make test`: 222/222 testów zakończonych sukcesem (100% passed).


## [2026-11-08] - Przywrócenie obiektów nieblokujących oraz selektywnej detekcji kolizji z przeszkodami

- **Świat i dane gry**:
  - [world/project.yaml](world/project.yaml): Przywrócono 400 dekoracyjnych obiektów nieblokujących (`flags.blocking: false`) na 35 planszach gry usuniętych pierwotnie w commit de5a444 (PR #22).
  - Usunięto skrypt tymczasowy [scripts/remove_non_blocking_objects.py](scripts/remove_non_blocking_objects.py).
- **Silnik gry i mechanika kolizji**:
  - [scenes/game.asm](scenes/game.asm): Przywrócono wywołanie `jsr check_dragon_blocking_collision` oraz odgałęzienie `bcc @check_pf3` w etykiecie `@check_blocking_obstacle`, umożliwiając bezkolizyjny przelot smoka przez obiekty nieblokujące przy jednoczesnym zachowaniu bezpiecznego zbierania sekretów (`check_dragon_secret_collision`).
- **Testy automatyczne**:
  - [tests/test_flame_collision.py](tests/test_flame_collision.py): Przywrócono test `test_dragon_no_crash_on_non_blocking_object` potwierdzający brak kolizji ze strefami nieblokującymi.
- **Portal i raporty**:
  - Zaktualizowano raporty JSON w [reports/portal/](reports/portal/) oraz [website/src/data/](website/src/data/) uwzględniające pełną mapę obiektów ze świata gry.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` (36 152 B) i aktualizacja mapy pamięci w [docs/memory_map.txt](docs/memory_map.txt).
  - `make test`: 222/222 testów zakończonych sukcesem (100% passed).
  - Portal Astro: pomyślna kompilacja 10 stron w `website/dist/`.


## [2026-11-04] - Implementacja oficjalnego portalu gry Jabberwocky (Astro, Tailwind CSS, pipeline JSON i GitHub Pages)
- **Eksporter danych i potok raportów**:
  - [scripts/export_portal_data.py](scripts/export_portal_data.py): Utworzono modułowy eksporter danych portalu z kompletną walidacją modeli Pydantic v2, generujący 9 ustrukturyzowanych raportów JSON w [reports/portal/](reports/portal/) oraz [website/src/data/](website/src/data/):
    - `game.json`: metadane, poezja Lewisa Carrolla, fizyka lotu sub-pixel 8.8, mechanika ziania ogniem, debounce, sterowanie.
    - `world.json`: 5 labiryntów, 35 ekranów, pre-renderowane matryce VRAM (440 B) i kolizji, rozpakowane współrzędne obiektów, paleta kolorów ANTIC 5 z `colors.yaml`.
    - `objects.json`: pełny katalog 168 obiektów z `objects.yaml`, wymiary, flagi, matryce kafelków, tagi, statystyki wystąpień w świecie.
    - `sprites.json`: sprajt PMG smoka Jabberwocka (8 klatek, 8×26 pikseli), bity wierszy, metadane sprzętowe.
    - `assets.json`: grafiki (`title.png` ANTIC F 320×175, `cover.png`), zestawy znaków (`game.fnt`, `text.fnt`), 6 znaków animowanych i 2 obracane.
    - `music.json`: kontener SAP Type C (Andrzej "Andy" Kidaj, 2003), 3 podutwory (Game Over, Gameplay, Title), relokacja do $9000/$9A00, koegzystencja POKEY SFX.
    - `memory.json`: segmenty z `docs/memory_map.json`, bufor PMG ($2000–$27FF), mirror ring buffer HSCROL ($6000–$641F), pasek statusu ($6420–$646F), zmienne Zero Page ($80–$89), bankowanie ROM (BASIC wyłączony w $A000, OS kernel w $C000), proweniencja binarnej i commit SHA.
    - `releases.json`: lista wydań z Git tags / GitHub Releases API (v0.10.0–v0.1.0) z linkami do `jabberwocky.xex`.
    - `latest.json`: szybkie podsumowanie najnowszej wersji, sumy kontrolne SHA-256 i kluczowa telemetria.
- **Automatyzacja budowania i testy**:
  - [Makefile](Makefile): Dodano cel `make portal_data` generujący i walidujący raporty JSON portalu oraz zaktualizowano cel `help`.
  - [tests/test_portal_data.py](tests/test_portal_data.py): Dodano 9 testów jednostkowych i integracyjnych weryfikujących generowanie plików, zgodność ze schematami Pydantic, spójność liczników ze źródłami YAML, metadane sprajtów, nienakładanie się segmentów pamięci, brak kolizji wolnej pamięci i bezpieczną obsługę braku binarki.
- **Statyczny portal WWW (website/)**:
  - [website/package.json](website/package.json), [website/astro.config.mjs](website/astro.config.mjs), [website/tailwind.config.mjs](website/tailwind.config.mjs), [website/tsconfig.json](website/tsconfig.json): Skonfigurowano stos Astro 4.16 + Tailwind CSS + TypeScript pod bazowy adres `site: 'https://grzes71.github.io'` i podścieżkę `base: '/jabberwocky'`.
  - [website/src/layouts/Layout.astro](website/src/layouts/Layout.astro): Układ bazowy z subtelnym efektem CRT scanlines, paletą dark fantasy i typografią Cinzel.
  - [website/src/components/Header.astro](website/src/components/Header.astro), [website/src/components/Footer.astro](website/src/components/Footer.astro): Responsywna nawigacja po 10 podstronach, etykieta najnowszej wersji, cytaty Carrolla i metadane platformy.
  - Zaimplementowano 10 stron portalu:
    - [website/src/pages/index.astro](website/src/pages/index.astro): Strona główna z prezentacją gry, grafiką ANTIC F, telemetrią na żywo i przyciskami pobierania.
    - [website/src/pages/game.astro](website/src/pages/game.astro): Mechanika gry, fizyka lotu 8.8, debounce, zianie ogniem, tabela sterowania joystickiem, maszyna stanów.
    - [website/src/pages/world.astro](website/src/pages/world.astro): Interaktywny World Explorer dla 5 labiryntów i 35 ekranów z siatką 40×11, filtrami warstw kolizji/sekretów oraz inspektorem kafelków.
    - [website/src/pages/objects.astro](website/src/pages/objects.astro): Katalog 168 obiektów z wyszukiwarką, filtrami tagów i flag oraz wizualną matrycą kafelków.
    - [website/src/pages/gallery.astro](website/src/pages/gallery.astro): Interaktywny odtwarzacz 8-klatkowej animacji smoka z filmstripem, galeria grafik i zestawy znaków.
    - [website/src/pages/music.astro](website/src/pages/music.astro): Architektura audio POKEY, lista utworów CMC i koegzystencja procedur SFX.
    - [website/src/pages/memory.astro](website/src/pages/memory.astro): Wizualizacja 64 KB przestrzeni adresowej, tabela segmentów, bufor kołowy HSCROL, Zero Page i proweniencja SHA-256.
    - [website/src/pages/technical.astro](website/src/pages/technical.astro): Szczegóły techniczne ANTIC Mode 5, display list, rejestry LMS na wiersz, 5. gracz GTIA i optymalizacje SoA w asemblerze 6502.
    - [website/src/pages/releases.astro](website/src/pages/releases.astro): Archiwum 10 wydań z changelogami i bezpośrednim pobieraniem `jabberwocky.xex`.
    - [website/src/pages/history.astro](website/src/pages/history.astro): Kamienie milowe rozwoju projektu, ekosystem trzech edytorów PySide6 i standardy testowania py65.
- **Wdrożenie GitHub Actions i repozytorium**:
  - [.github/workflows/portal-deploy.yml](.github/workflows/portal-deploy.yml): Zbudowano dedykowany przepływ CI/CD (triggery: push main, release published, workflow_dispatch, pull_request w trybie walidacji) instalujący MADS i Make, budujący binarkę i telemetrię, walidujący testy i wdrażający portal na GitHub Pages (wyłącznie poza PR).
  - [.gitignore](.gitignore): Dodano reguły wykluczające artefakty budowania portalu (`website/node_modules/`, `website/dist/`, `website/.astro/`).
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` i walidacja mapy pamięci (kod wyjścia 0).
  - `make portal_data`: pomyślne wygenerowanie 9 raportów JSON w `reports/portal/` i `website/src/data/` (kod wyjścia 0).
  - `pytest`: 222 testy zakończone sukcesem (100% passed w 20.33s).
  - `npm ci && npm run check && npm run build`: pomyślna walidacja typów (0 błędów, 0 ostrzeżeń) i zbudowanie 10 statycznych stron w `website/dist` (kod wyjścia 0).


## [2026-11-02] - Usunięcie false positive kolizji z przeszkodami przy zbieraniu przedmiotów podczas szybkiego lotu
- **Silnik gry i detekcja kolizji**:
  - [engine/flame_collision.asm](engine/flame_collision.asm):
    - Rozszerzono detekcję kolizji ze znajdźkami (sekrety i obiekty interaktywne) o kolumnę 7 (`blocking_col7`, `fc_dx7`, `fc_has_col7`), ponieważ przy przesunięciu `HSCROL > 0` (np. przy dynamicznym i szybkim przewijaniu) sprite smoka (kolory zegarowe 64..71) nakłada się na kolumnę 7 (zegary 61..66) w rejestrze sprzętowym `P0PF`.
    - Zainicjalizowano i włączono buforowanie kolumny 7 w `init_blocking_cols`, `shift_blocking_cols` oraz czyszczenie w `erase_cur_object`.
    - Naprawiono kontrakt zwracania flagi Carry w `check_dragon_secret_collision`: flaga Carry jest ustawiana (`SEC`) wyłącznie wtedy, gdy faktycznie zebrano i skasowano obiekt (`fc_secret_collected != 0`), a w przeciwnym razie jest czyszczona (`CLC`).
  - [scenes/game.asm](scenes/game.asm):
    - W procedurze `check_dragon_collisions` dodano sprawdzanie flagi Carry po wywołaniu `check_dragon_secret_collision`: przy udanym zebraniu przedmiotu następuje wyzerowanie licznika debounce `dragon_hit_pending = 0` i natychmiastowe przejście do `@check_pf3`, eliminując fałszywą rejestrację kolizji ze ścianą/przeszkodą i niepożądaną śmierć smoka przy szybkim locie.
- **Narzędzia pomocnicze i testy**:
  - [sprite_studio/image_import.py](sprite_studio/image_import.py): Ustawiono domyślny `color_mode: int | None = 2` w `import_raster_frames`, przywracając zgodność z testami importu obrazów rastrowych w trybie monochromatycznym.
  - [tests/test_secret_collision.py](tests/test_secret_collision.py): Zaktualizowano `test_fire_breathing_still_collects_secrets` o dynamiczne pobieranie współrzędnych sekretu przez `find_secret_on_screen0`, dodano test szybkiego lotu smoka `test_fast_scroll_secret_pickup_no_crash` oraz test zbierania sekretów w kolumnie 7 `test_secret_pickup_in_col7`.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` oraz generowanie i walidacja mapy pamięci bez nakładania segmentów.
  - `pytest`: 213 testów zakończonych sukcesem (100% passed).

## [2026-11-02] - Uporządkowanie reguł agenta (.agents) względem rzeczywistego projektu
- **Kontekst i architektura**:
  - [.agents/AGENTS.md](.agents/AGENTS.md): Przepisano dokument — usunięto nieistniejące odwołania (`ARCHITECTURE.md`, `MEMORY_USAGE.md`, katalogi `lib/`, `assets/`, `data/`, skrypt `check_memory.py`), dodano faktyczny graf celów `make` (`all` = `xex` + `check_memory`, testy osobno przez `make test`), realne drzewo katalogów (m.in. `world/`, `chars/`, `sprites/`, `texts/`, `fonts/`, `music/`, trzy edytory PySide6), tabelę generatorów SSOT → `gen/`, rzeczywistą pętlę główną (`RTCLOK+2` → `Audio_Update` → `update_input` → `dispatch_state`), obsługę przerwań (`VDSLST`, `SETVBV` typ 7, `NMIEN`) oraz rzeczywisty wzorzec testów py65 (`load_xex` + `gen/jabberwocky.lab`).
  - [.agents/AGENTS.md](.agents/AGENTS.md): Uzupełniono tabelę umiejętności do ośmiu pozycji (`altirra-bridge`, `py65`, `done`, `git-push` obok wcześniejszych) wraz z informacją, że `done`/`git-push` zastąpiły usunięte `.agents/workflows/*.md`.
- **Reguły**:
  - [.agents/rules/01-global-rules.md](.agents/rules/01-global-rules.md): Poprawiono nazwę binarki (`jabberwocky.xex` zamiast `call_of_the_wintermon.xex`), zastąpiono nieegzekwowalną regułę „manifestu” jawną listą plików SSOT, dodano zakaz edycji artefaktów (`gen/`, `*.xex`, `docs/memory_map.*`) oraz wymóg weryfikacji `make all` + `make test`.
  - [.agents/rules/02-asm-6502-rules.md](.agents/rules/02-asm-6502-rules.md): Dopisano reguły projektu (equaty wyłącznie z `hardware.asm`, deklaracje ZP w `zeropage.asm`, kolejność `org` z wyjątkiem stubów `INITAD`/`RUNAD`, obszary rezerwowane w runtime: PMG `$2000-$27FF`, bufor kołowy `$6000-$641F`, pasek statusu `$6420-$646F`) i złagodzono wymóg liczenia cykli do budżetu cyklowego dla procedur krytycznych.
  - [.agents/rules/03-python-tools-rules.md](.agents/rules/03-python-tools-rules.md): Uszczegółowiono stos (pydantic v2, `argparse`, deterministyczne wyjście `gen/` z nagłówkiem AUTO-GENERATED), dodano sekcję o edytorach `*_studio/` i testach GUI bez `pytest-qt`.
  - [.agents/rules/04-history-rules.md](.agents/rules/04-history-rules.md): Doprecyzowano język wpisów (polski), wymóg sekcji `**Weryfikacja**` z realnymi wynikami oraz powiązanie z umiejętnością `done`.
  - [.agents/rules/05-tests.md](.agents/rules/05-tests.md): Zastąpiono nieistniejące pliki (`manifest.yaml`, `manifest.json`, `scenes/*.json`, `definitions.json`) rzeczywistymi źródłami SSOT i dodano kontrakt harnessu py65 (`parse_labels`, `load_xex`, `clean_mpu`, `run_subroutine`).
  - [.agents/rules/06-altirra-sdl-rules.md](.agents/rules/06-altirra-sdl-rules.md): Poprawiono nazwę binarki, dodano wymagany `PYTHONPATH` do SDK (`AltirraBridge/sdk/python` — pakiet nie jest instalowany w `.venv`), potwierdzone wobec `client.py` wywołania (`from_token_file`, `boot`, `frame`, `regs`, `peek`, `joy`, `key`, `screenshot`) i wskazanie umiejętności `altirra-bridge` jako źródła protokołu.
  - [.agents/rules/render.asm](.agents/rules/render.asm): Usunięto plik — nie jest regułą (brak frontmattera), a wszystkie jego symbole (`GAME_VRAM`, `tileset_*`, `flip_byte_2bpp`) nie występują w projekcie.
- **Porządki towarzyszące**:
  - [.geminiignore](.geminiignore): Poprawiono nagłówek (`.geminiignore — Jabberwocky` zamiast `.antigravityignore — Dziki Zgon`).
  - [README.md](README.md): Usunięto nieaktualną tabelę mapy pamięci (m.in. `$080B-$2009`, `$6000-$620F`, `$6300-$634F`, `$6400-$660F`, `$B000-$BB25`) na rzecz zwięzłych granic i odwołania do generowanego `docs/memory_map.txt`; usunięto zaszyty licznik testów.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja `jabberwocky.xex` oraz walidacja mapy pamięci.
  - `pytest`: 209 testów zakończonych sukcesem; 2 testy `tests/test_image_import.py` (fit-mode) pozostają czerwone — niezwiązane z tą zmianą, wynikające z nieukończonych modyfikacji `sprite_studio/`.
  - Wszystkie 55 ścieżek przywoływanych w `AGENTS.md` i regułach zweryfikowano jako istniejące.

## [2026-11-02] - Usunięcie obiektów nieblokujących ze screenów oraz obsługa kolizji jako katastrofy
- **Narzędzia i prekompilacja danych**:
  - Utworzono narzędzie [scripts/remove_non_blocking_objects.py](scripts/remove_non_blocking_objects.py) do automatycznego usuwania wszystkich obiektów dekoracyjnych/nieblokujących (`flags.blocking == False`, `interactive == False`, `secret == False`) ze wszystkich 35 plansz gry w [world/project.yaml](world/project.yaml). Usunięto łącznie 400 instancji obiektów tła (krzaki, woda, bagna, krzyże, pomosty).
  - Zachowano obiekty typu sekret oraz interaktywne NPC (144 instancje).
- **Silnik gry i mechanika kolizji**:
  - [scenes/game.asm](scenes/game.asm): W procedurze `check_dragon_collisions` usunięto warunek `jsr check_dragon_blocking_collision` i odgałęzienie `bcc @check_pf3` zezwalające na bezkolizyjny przelot przez obiekty nieblokujące. Odtąd każde potwierdzone zderzenie z obiektem lub ścianą na warstwach PF0–PF2 (po upływie 5 klatek debouncingu, przy braku ziania ogniem) bezpośrednio wywołuje `start_dragon_crash`.
- **Testy automatyczne**:
  - [tests/test_flame_collision.py](tests/test_flame_collision.py): Zaktualizowano test `test_dragon_no_crash_on_non_blocking_object` do `test_dragon_crash_on_any_playfield_object`, weryfikujący kraksę w 5. klatce przy kontakcie z dowolnym obiektem playfield.
- **Weryfikacja**:
  - `make all`: pomyślna kompilacja zasobów, asemblacja `jabberwocky.xex` oraz walidacja mapy pamięci.
  - `pytest`: 211 testów zakończonych sukcesem (100% passed).

## [2026-10-18] - Usprawnienia dopasowania i wysokości klatek przy imporcie obrazów
- **Moduł importu i binaryzacji**:
  - [sprite_studio/image_import.py](sprite_studio/image_import.py): Dodano obsługę trybów dopasowania `fit_mode` (`"fit"` - zachowanie proporcji z czystym marginesem, `"stretch"` - rozciągnięcie do pełnego $8 \times H$ bez marginesów, `"crop"` - zoom i obcięcie marginesów bocznych). Naprawiono wypełnienie letterboxu (komórki poza faktycznym obszarem obrazu bezwzględnie otrzymują `'0'`, eliminując niepożądane pasy po inwersji).
- **Interfejs okna dialogowego i integracja**:
  - [sprite_studio/widgets/import_dialog.py](sprite_studio/widgets/import_dialog.py): Dodano pole `Target Height (H)` z przyciskiem `Auto Height` (automatycznie wyliczającym wysokość proporcjonalną do proporcji klatki źródłowej) oraz selektor trybu dopasowania (`Fit Mode`).
  - [sprite_studio/main.py](sprite_studio/main.py): Zaktualizowano `action_import_image` o dynamiczną aktualizację wysokości sprite'a do wysokości wybranej w oknie importu.
- **Testy jednostkowe**:
  - [tests/test_image_import.py](tests/test_image_import.py): Dodano testy `test_12_white_background_padding_not_inverted` oraz `test_13_stretch_fit_mode`, zaktualizowano testy UI.
- **Weryfikacja**:
  - `pytest`: 197 testów zakończonych sukcesem (100% passed).
  - `make all`: pomyślna kompilacja zasobów i asemblacja projektu.

## [2026-10-18] - Czyszczenie klatki sprite'a (Clear Frame)
- **Funkcjonalność edytora**:
  - [sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py): Dodano przycisk `Clear` w pasku transformacji osi czasu oraz sygnał `clear_requested`.
  - [sprite_studio/main.py](sprite_studio/main.py): Dodano obsługę czyszczenia aktualnej klatki (`_on_clear_frame`), akcję w menu `Edit → Clear Frame` oraz pełną integrację z historią poleceń Undo/Redo.
- **Testy jednostkowe**:
  - [tests/test_sprite_studio_frame_ops.py](tests/test_sprite_studio_frame_ops.py): Dodano testy operacji czyszczenia klatki (zerowanie pikseli do `'00000000'`, operacje Undo/Redo oraz kliknięcie przycisku na osi czasu).
- **Weryfikacja**:
  - `pytest`: 195 testów zakończonych sukcesem (100% passed).
  - `make all`: pomyślna kompilacja zasobów i asemblacja projektu.

## [2026-10-18] - Opcja INVERSE przy imporcie obrazu w Sprite Editorze
- **Moduł importu obrazu**:
  - [sprite_studio/image_import.py](sprite_studio/image_import.py): Dodano parametr `inverse: bool = False` do funkcji `convert_frame_to_binary` oraz `import_raster_frames`, umożliwiający negację pikseli ('1' $\leftrightarrow$ '0') podczas binaryzacji wyciętych klatek.
- **Interfejs okna dialogowego**:
  - [sprite_studio/widgets/import_dialog.py](sprite_studio/widgets/import_dialog.py): Dodano pole wyboru `Inverse (Invert pixels)` w parametrach okna `ImageImportDialog`, z natychmiastowym przeliczaniem podglądu binarnego w pamięci.
- **Testy jednostkowe**:
  - [tests/test_image_import.py](tests/test_image_import.py): Dodano test `test_11_inverse_option` oraz weryfikację przełączania opcji `chk_inverse` w testach UI.
- **Weryfikacja**:
  - `pytest`: 193 testy zakończone sukcesem (100% passed).
  - `make all`: pomyślna kompilacja zasobów i asemblacja projektu.

## [2026-10-18] - Odwracanie klatki sprite'a (Inverse Frame)
- **Funkcjonalność edytora**:
  - [sprite_studio/widgets/timeline.py](sprite_studio/widgets/timeline.py): Dodano przycisk `Inverse` w pasku transformacji osi czasu oraz sygnał `inverse_requested`.
  - [sprite_studio/main.py](sprite_studio/main.py): Dodano obsługę odwracania pikseli aktywnej klatki (`_on_inverse_frame`), akcję w menu `Edit → Inverse Frame` oraz pełną integrację z historią poleceń Undo/Redo.
- **Testy jednostkowe**:
  - [tests/test_sprite_studio_frame_ops.py](tests/test_sprite_studio_frame_ops.py): Dodano testy operacji odwracania klatki (zamiana '0' $\leftrightarrow$ '1', zachowanie wymiarów, operacje Undo/Redo oraz kliknięcie przycisku na osi czasu).
- **Weryfikacja**:
  - `pytest`: 192 testy zakończone sukcesem (100% passed).
  - `make all`: pomyślna kompilacja zasobów i asemblacja projektu.

## [2026-10-18] - Import grafiki rastrowej w Sprite Editorze (Raster Image Import)
- **Moduł importu i konwersji**:
  - [sprite_studio/image_import.py](sprite_studio/image_import.py): Dodano bezstanowy moduł do wczytywania plików PNG, JPG/JPEG i BMP, automatycznego podziału na $N$ klatek (poziomo lub pionowo z równomiernym rozkładem pikseli reszty, różnica wymiarów $\le 1$ px), centrowania i dopasowania do proporcji sprite'a $8 \times H$ z dopełnieniem czernią (letterbox) oraz binaryzacji opartej o luminancję ($Y = 0.2126R + 0.7152G + 0.0722B$) ze zmiennym progiem (0–100%).
- **Interfejs użytkownika**:
  - [sprite_studio/widgets/import_dialog.py](sprite_studio/widgets/import_dialog.py): Zaimplementowano okno dialogowe `ImageImportDialog` z podglądem źródła i wizualizacją linii podziału, interaktywną kontrolą kierunku i liczby klatek, suwakiem progu binaryzacji oraz powiększonym podglądem siatki binarnej wybranej klatki.
  - [sprite_studio/main.py](sprite_studio/main.py): Dodano opcję `Import Image...` (`Ctrl+I`) w menu `File`, zintegrowaną z transakcyjnym mechanizmem Undo/Redo edytora.
- **Testy automatyczne**:
  - [tests/test_image_import.py](tests/test_image_import.py): Zaimplementowano 17 testów jednostkowych i akceptacyjnych sprawdzających m.in. podział, kolejność klatek, zachowanie proporcji, skrajne wysokości ($H=1, 22, 255$), kompozycję kanału alfa, formaty JPG/BMP/PNG oraz integrację z `MainWindow`.
- **Weryfikacja**:
  - `pytest`: 190 testów zakończonych sukcesem (100% passed).
  - `make all`: pomyślna kompilacja zasobów i asemblacja projektu.

## [2026-09-21] - Aktualizacja obiektów na planszach wioski (Village Screen Improvements)
## [2026-10-13] - Weryfikacja skilli mads i py65
- [.agents/skills/mads/](.agents/skills/mads): zweryfikowano wszystkie 53 pliki względem lokalnej oficjalnej dokumentacji (`C:/Apps/Mad-Assembler-2.1.6/doc/mads_eng.html` i `mads.html`) oraz testów asemblacji binarką MADS 2.1.7. Poprawki m.in.: pseudokomendy bez kropki (`org`, `dta`, `ins`, `ift` — `.ORG`/`.DTA`/`.INS`/`.IFT` to *Unknown directive*), `.LONGA/.LONGI ON|OFF` istnieją i tylko ustawiają szerokość (bez `SEP`/`REP`, w odróżnieniu od `.A8/.A16/.I8/.I16`, które je emitują), cudzysłowy w `dta`, `.ENDS` + `.LEN`/`.SIZEOF` zamiast samej nazwy struktury, `.ARRAY[n]` = n elementów, ekspansje `@CALL/@EXIT`/`@PUSH`, `INS *` = XOR $80, `INS 'file',-N` = ostatnie N bajtów, adresy i nagłówki bloków (`$FFFA`/`$FFFE`/`$FFFD`/`$FFFB`/`$FFFC`, blok `$FFEE`), zasady etykiet w `.RELOC`/`blk`/bankach (`LMB/NMB/RMB` tylko z `#`, nie w kolumnie 0), martwe odsyłacze i anchory w plikach-routerach, `-bc`/`-ml` w opcjach wiersza poleceń.
- [.agents/skills/py65/SKILL.md](.agents/skills/py65/SKILL.md): zweryfikowano względem py65 1.2.0 z `.venv/Lib/site-packages/py65` i testów wykonawczych. Poprawki: `mpu.irq()`/`mpu.nmi()` istnieją (wcześniejsze „brak przerwań" było nieprawdą), `reset()` bierze `pc` z argumentu konstruktora (domyślne 0 to nie wektor RESET; `pc=None` czyta `$FFFC/$FFFD`), nieudokumentowane opkody są 2-bajtowymi no-opami bez wyjątku, kolejność stosu dla `RTI` (PC, potem P), wydajność zmierzona ~10^6 prostych kroków/s, doprecyzowane `.lab` (MADS wypisuje symbole wielkimi literami, etykiety lokalne jako `PROC.@LOOP`), `load_xex` nie wykonuje segmentów INIT/RUNAD.

## [2026-10-13] - Weryfikacja i korekta pozostałych skilli atari8bit
- [.agents/skills/atari8bit/](.agents/skills/atari8bit): zweryfikowano wszystkie pliki skilli (poza wcześniej poprawionym `graphics/character-modes.md`) względem Wikipedii, De Re Atari, Altirra HRM, źródeł OS (Altirra Modular Kernel ROM — `atari800/emuos`), repo `tebe6502/Mad-Assembler` oraz firmware FujiNet; dane halucynowane usunięto lub poprawiono.
- [hardware/antic](.agents/skills/atari8bit/hardware/antic), [graphics/display-lists](.agents/skills/atari8bit/graphics/display-lists): błędna matryca bajtów display listy, fałszywe „JVB na każdej linii", złe adresy cieni (`CHACT $02F3`, `CHBAS $02F4`), wymyślone budżety cykli DMA/DLI i reguły 4 KB.
- [hardware/gtia](.agents/skills/atari8bit/hardware/gtia), [graphics](.agents/skills/atari8bit/graphics): poprawione znaczenie `PRIOR`, model koloru (8-bit hue+luma), rejestry `$D000-$D01F` (odczyt/zapis), fałszywe palety i kernele HIP/RIP/TIP, model zapisu bitmap ANTIC 8-F.
- [hardware/pokey.md](.agents/skills/atari8bit/hardware/pokey.md), [hardware/cpu](.agents/skills/atari8bit/hardware/cpu): AUDCTL (bit 6/5 = zegar 1.79 MHz, bit 0 = 15 kHz), wzory częstotliwości z poprawkami +4/+7, tabele IRQEN/SKCTL/SKSTAT; cykle i flagi 6502/65C02/65816 oraz nieudokumentowane opkody potwierdzone.
- [audio](.agents/skills/atari8bit/audio): przepisany kernel 4-bit PCM (poprzedni nie synchronizował się z VCOUNT, miał martwe gałęzie i odwróconą kolejność nibbli), tempo 7,85 kHz zamiast 3,9 kHz, poprawne liczby cykli ISR, usunięta wymyślona matematyka PDM, poprawne wejścia `RASTERMUSICTRACKER` (init, `+3` play, `+9` silence), `STEREOMODE` i tempo NTSC/PAL.
- [system](.agents/skills/atari8bit/system): sloty kartridży 800 (lewy `$A000-$BFFF`, prawy `$8000-$9FFF`), `SETVBV` (X = starszy bajt, Y = młodszy), PORTB bit 6 (XEGS), nagłówek ATR (16 B), kody SIO/CIO, ATASCII i kody wewnętrzne, tabela skanów klawiatury wg `emuos/src/keytable.s`, `SHFLOK $02BE` vs `CRSINH $02F0`, obsługa myszy/light pena, mapa 5200.
- [algorithms](.agents/skills/atari8bit/algorithms), [tooling](.agents/skills/atari8bit/tooling), [exotics](.agents/skills/atari8bit/exotics): m.in. reguły `RECIP`/`VSCROL`/`SDLSTL` w 3D, liczniki komparatorów sieci sortujących, formaty RLE/LZ4/Exomizer/DEFLATE, rejestry VBXE na `$D640-$D65F`, komendy i identyfikatory FujiNet wg firmware, usunięte nieistniejące ścieżki źródłowe.
- Weryfikacja empiryczna: [standard-macros.asm](.agents/skills/atari8bit/algorithms/macros/standard-macros.asm) asembluje się w MADS 2.1.7 (wszystkie 63 makra) i przechodzi 115 testów numerycznych w py65 (16/32-bit add/sub/mul/div, przesunięcia, neg/abs/not/cmp, kopiowanie bloków z nakładaniem).
- Ustalenia składni MADS 2.1.7 (zweryfikowane empirycznie): `ASL A`/`LSR A`/`ROL A`/`ROR A` są odrzucane (poprawnie `ASL`/`ASL @`), instrukcje rozdziela `\` (nie `:` — `:` tylko łączy mnemoniki dzielące jeden argument, np. `lda:cmp:req 20`), kod 65816 wymaga `opt c+`, etykiety `?nazwa` muszą startować w kolumnie 0 (lub `opt ?+`), `BLK`/`.RELOC` nie mogą startować w kolumnie 0. Notka zbiorcza w `SKILL.md`.

## [2026-10-12] - Korekta skilla atari8bit/graphics/character-modes.md
- [.agents/skills/atari8bit/graphics/character-modes.md](.agents/skills/atari8bit/graphics/character-modes.md): Pełne przepisanie — usunięto błędne dane (nieistniejące tryby znakowe 0/1/F, zła tabela bajtów/linię np. "mode 2: 20 B", CHBASE/CHACTL pod złymi adresami `$02F9/$02FA`, zmyślona semantyka CHACTL jako trybu zapisu OR/AND, sekcje o POKEY/AUDCTL).
- Nowa treść zweryfikowana z Wikipedią (ANTIC: CHACTL/CHBASE, Glyph Rendering) i De Re Atari / Altirra HRM: tabela trybów 2–7 (32/40/48 i 16/20/24 B/linię, linie skanowania, rozmiar/wyrównanie zestawu), CHBASE `$D409`/CHBAS `$02F4`, CHACTL `$D401`/CHACT `$02F3` (bity blank/inverse/reflect), mapowanie descenderów trybu 3, kolory par bitów trybów 4/5 (COLPF3 przy bicie 7), kolory trybów 6/7, DLI swap fontu, zakresy VSCROL, technika soft-pixel 2×2.

## [2026-10-12] - Dodano skill py65
- [.agents/skills/py65/SKILL.md](.agents/skills/py65/SKILL.md): Nowy skill opisujący API py65 (MPU, stack helpers, ObservableMemory), wzorzec harnessu testowego projektu (`load_xex`, `parse_labels`, `run_subroutine`), pułapki (brak sprzętu Atari, INIT/RUNAD, RTI vs RTS).

## [2026-09-30] - Zwiększenie bazowej prędkości przewijania (SCROLL_BASE_SPEED)
- [scenes/game.asm](scenes/game.asm): Zwiększono domyślną prędkość przelotową `SCROLL_BASE_SPEED` z `$00C0` (0.75 px/klatkę) do `$0100` (1.0 px/klatkę = 1 zegar koloru na ramkę), podnosząc dynamikę rozgrywki po wdrożeniu bezkopiowego bufora kołowego.
- `make all`: Pomyślna asemblacja MADS i regeneracja `jabberwocky.xex`.
- `pytest tests`: Wszystkie 187 testów przeszły pomyślnie (100% passed).

## [2026-09-30] - Implementacja bufora lustrzanego (Mirror Ring Buffer) z per-row LMS
- **Architektura Mirror Ring Buffer z per-row LMS**:
  - Zastąpiono procedurę kopiowania całego bufora ekranu (`shift_vram_left`, koszt ~4,900 cykli CPU/skok kolumny) bezkopiowym buforem kołowym z powieleniem lustrzanym (Mirror Ring Buffer) i per-row LMS, redukując koszt przesunięcia gruboziarnistego do zaledwie ~180 cykli CPU (zapis 1 kolumny: 11 wierszy × 2 zapisy).
  - Geometria bufora: 11 wierszy ANTIC Mode 5 w przestrzeni `$6000-$641F` (`GAME_ACTION_VRAM`), każdy wiersz o szerokości 96 bajtów (`ACTION_ROW_STRIDE = 96`: 48 bajtów danych właściwych + 48 bajtów lustrzanego powielenia). Cały bufor zajmuje 1056 B i mieści się w całości wewnątrz pojedynczej 4-kilobajtowej strony ANTIC (`$6000-$6FFF`), wykluczając ryzyko przekroczenia granicy 4 KB.
- **Display List i przerwanie VBLANK**:
  - [main.asm](main.asm): Rozbito blok ekranu akcji `dlist_game_action_lms` w `dlist_game` na 11 niezależnych instrukcji LMS dla każdego wiersza (`DL_MODE_5 | DL_LMS | DL_HSCROL, a(GAME_ACTION_VRAM + r * 96)`). Zaktualizowano stałą `ACTION_ROW_STRIDE = 96` oraz adres dolnego paska statusu `GAME_STATUS_VRAM = $6420`.
  - [scenes/game.asm](scenes/game.asm): W przerwaniu `vblank_game` dodano wywołanie procedury `update_ring_dlist_lms`, która atomowo aktualizuje 11 wskaźników LMS w Display List na podstawie przesunięcia `ring_col_offset` (`dlist_game_action_lms + 3*r + 1/2 = row_base[r] + ring_col_offset`), gdy ustawiona jest flaga `ring_lms_pending`.
- **Procedury przewijania i streamingu**:
  - [scenes/game.asm](scenes/game.asm):
    - W `scroll_playfield_step` zaimplementowano inkrementację `ring_col_offset` (z zawijaniem modulo 48), wyliczenie kolumny zapisu `ring_write_col = (ring_col_offset - 1) mod 48` oraz wywołanie `stream_incoming_col` lub `stream_tail_col`.
    - W `stream_incoming_col` i `stream_tail_col` zaimplementowano zapis nowego kafelka jednocześnie pod offset `ring_write_col` (połowa pierwotna) oraz `ring_write_col + 48` (połowa lustrzana) dla wszystkich 11 wierszy.
    - W `init_level_screens` dodano inicjalizację bufora: zerowanie 1056 B, kopiowanie kafelków z krokiem 96 bajtów, powielenie kolumn 0..47 do 48..95 oraz inicjalne ustawienie 11 wskaźników LMS.
    - Procedurę `shift_vram_left` zastąpiono bezpiecznym `rts` (backward compatibility stub).
- **Obsługa kolizji i usuwania obiektów w buforze kołowym**:
  - [engine/flame_collision.asm](engine/flame_collision.asm):
    - Zaktualizowano tablice offsetów wierszy `vram_row_offsets_lo` i `vram_row_offsets_hi` dla kroku 96 bajtów (`r * 96`).
    - W procedurze niszczenia przeszkód `erase_cur_object` uwzględniono przesunięcie kołowe: obliczanie pozycji kolumny w buforze `ring_c = (screen_col + ring_col_offset) % 48` oraz jednoczesne wymazywanie znaku pod indeksem `ring_c` oraz w lustrzanej połówce `ring_c + 48`.
- **Dostosowanie testów i weryfikacja**:
  - [tests/test_scrolling.py](tests/test_scrolling.py): Zaktualizowano testy `test_init_level_screens_emulation`, `test_scroll_playfield_step_streams_column`, `test_vblank_game_commits_hscrol_and_lms_swap`, `test_shift_vram_left_emulation` oraz `test_dragon_respawn_restarts_level_from_beginning`, weryfikując poprawność kroku 96 bajtów, synchronizację per-row LMS oraz lustrzane powielanie kolumn.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py), [tests/test_secret_collision.py](tests/test_secret_collision.py): Zaktualizowano adresację wierszy na krok 96 bajtów.
  - `make all`: Pełna kompilacja MADS i weryfikacja mapy pamięci (23.6% wolnego RAM).
  - `pytest tests`: Wszystkie 187 testów zakończone sukcesem (100% passed).

## [2026-09-29] - Integracja podsystemu audio CMC/SAP z gra (CMC Audio Integration)
- **Ekstrakcja i relokacja danych muzycznych**:
  - [scripts/extract_sap.py](scripts/extract_sap.py): Zaimplementowano dedykowany parser pliku kontenera SAP (`music/music.sap`), ekstrakcje segmentu CMC oraz automatyczna relokacje z bazowego adresu `$8400` do `$9000-$9921` (2338 bajtow) z przeliczaniem tablicy 28 wskaznikow do instrumentow i patternow oraz rygorystyczna walidacja granic pamieci i formatu SAP TYPE C.
  - [Makefile](Makefile): Wprowadzono automatyczna regule budowania pliku binarnego `gen/music.cmc` przy kazdej zmianie `music/music.sap` lub `scripts/extract_sap.py`.
- **Relokowalny player CMC**:
  - [engine/cmc_player_reloc.asm](engine/cmc_player_reloc.asm): Zaadaptowano relokowalny odtwarzacz Chaos Music Composer z oficjalnego pakietu MADS, osadzajac go w pamieci pod adresem `$9A00-$A155` (1878 bajtow).
  - Usunieto instrukcje zdefiniowane pod adresami Zero Page OS, zachowujac w pelni bezpieczne odkladanie i przywracanie komorek `$FC-$FF` na stosie wewnatrz procedury `play`.
- **Modul silnika audio i integracja z gra**:
  - [engine/music.asm](engine/music.asm): Zaimplementowano interfejs wysokiego poziomu ze scisle zdefiniowanym ABI (pelne zachowanie rejestrow `A, X, Y` na wyjsciu): `Music_PlaySong(A)` (inicjalizacja 2-etapowa CMC z buforowaniem biezacego utworu i zabezpieczeniem przed utrata indeksu), `Music_Update` (50 Hz tick wywolywany po VBLANK z pelnym zabezpieczeniem rejestrow) oraz `Music_Stop` (wyciszenie rejestrow POKEY `$D200..$D208`).
  - [engine/sound.asm](engine/sound.asm): Dodano procedure `Audio_Update` spinajaca odtwarzanie muzyki z silnikiem gry.
  - [main.asm](main.asm): Dodano segmenty asemblera dla muzyki (`$9000`) i playera (`$9A00`) z zachowaniem rosnacego porzadku adresow `org`, dolaczono wywolanie `jsr Audio_Update` w glownej petli `main_loop` po synchronizacji z klatka.
  - [scenes/title.asm](scenes/title.asm), [scenes/game.asm](scenes/game.asm), [scenes/gameover.asm](scenes/gameover.asm): Podpieto odpowiednie subsongi przy wejsciu do scen: `MUSIC_TITLE` (subsong 2), `MUSIC_GAMEPLAY` (subsong 1), `MUSIC_GAME_OVER` (subsong 0).
- **Rozwiazanie konfliktu CMC music ↔ SFX**:
  - [scenes/game.asm](scenes/game.asm): W procedurze `update_fire_sound` usunieto bezwarunkowe zerowanie rejestrow glosnosci `AUDC1` i `AUDC2` przy braku ziania ogniem (`fire_state == 0`). Dzieki temu w trakcie normalnej rozgrywki CMC zachowuje pelna kontrole nad wszystkimi 4 kanalami POKEY. W momencie ziania ogniem (`fire_state != 0`) SFX chwilowo przejmuje kanaly 1 i 2, a po zakonczeniu efektu nastepne wywolanie `Music_Update` automatycznie przywraca brzmienie muzyki.
- **Testy i weryfikacja**:
  - [tests/test_music.py](tests/test_music.py): Dodano 8 zautomatyzowanych testow py65 sprawdzajacych poprawnosc subsongow 0/1/2, weryfikacje 1000 wywolan procedury `play`, scisle zachowanie rejestrow A/X/Y, pomiar maksymalnego zaglebienia stosu (min SP: PlaySong=$F0, Update=$EF, Stop=$F2), nienaruszalnosc Zero Page `$FC-$FF`, przejscia miedzy scenami oraz koegzystencje muzyki i SFX bez ziania ogniem, z aktywnym ogniem i po jego zakonczeniu.
  - `make all`: 100% sukces kompilacji; mapa pamieci zwalidowana z zachowaniem 23.1% wolnego RAM (10,899 B wolnej przestrzeni).
  - `make test`: Wszystkie 187 testow zakonczone sukcesem (100% passed).

- **Korekta testów**:
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Poprawiono dekodowanie kolumny w `find_object_idx_on_screen0` z maski `0x0F` na `0x1F` (`obj_col = (pxy & 0x1F) * 2`), zgodnie z asemblerową implementacją w [engine/flame_collision.asm](engine/flame_collision.asm).
    - Zaktualizowano 4 testy py65 (`test_flame_destroys_object_in_path`, `test_flame_different_row_does_not_destroy_object`, `test_flame_destroyed_object_not_reprocessed`, `test_flame_non_blocking_object_not_destroyed`), aby targetowały istniejący na planszy `FOREST_01` obiekt `ROCK_GREEN` (kod 56, wiersz 10, kolumna 6, VRAM kolumny 10..12) zamiast nieistniejącego obiektu pod dawnymi współrzędnymi.
    - Plik [world/project.yaml](world/project.yaml) pozostał nienaruszony (zero modyfikacji).
- **Weryfikacja**:
  - `make all`: czysta kompilacja i generowanie mapy pamięci (32.3% wolnego RAM).
  - `make test`: 179/179 testów py65 i testów jednostkowych zakończonych sukcesem (100% passed).


## [2026-09-24] - Płynne wsunięcie ekranu tytułowego z dołu do góry (Title Screen Slide-Up)
- **Funkcjonalność**: Zaimplementowano sprzętowy efekt płynnego wjazdu ekranu tytułowego (Slide-Up) od dolnej krawędzi telewizora ku górze, wywoływany wyłącznie jednorazowo po przejściu ze `STATE_INTRO`. Przy kolejnych wejściach na ekran tytułowy (np. z `STATE_GAME_OVER` lub `STATE_TOP_SCORES`) ekran wyświetla się natychmiastowo. Wciśnięcie przycisku FIRE w trakcie animacji natychmiast przerywa wsuwanie i przechodzi do rozgrywki (`STATE_GAME`).
- **Architektura & Rozwiązanie sprzętowe ANTIC**:
  - Wykorzystano podwójne buforowanie Display Listy (`$6000` i `$6100` w wolnej przestrzeni `GAME_ACTION_VRAM`) ze stałą liczbą 199 scanline'ów w każdej klatce animacji (`top_blanks + title_slide_lines = 199`).
  - Generator DLIST (`build_slide_dlist`) dynamicznie buduje instrukcje pustych linii (`DL_BLANK8` oraz resztę `DL_BLANK1..DL_BLANK7`) oraz linie graficzne `DL_MODE_F` z zachowaniem reguły granicy 4 KB (`VRAM_ADDR = $4000` dla linii 0..101 oraz `VRAM_ADDR + $1000 = $5000` od linii 102).
  - W trakcie wsuwania odtwarzacz PMG i przerwania DLI paska informacyjnego są wygaszone. Po osiągnięciu pozycji spoczynkowej procedura `title_finish_slide` płynnie przełącza wektor na `dlist_title` ($6610), aktywuje zielone sprajty graczy (`GRACTL = 2`, `SDMCTL = $3A`) oraz włącza DLI scrollera tekstu (`NMIEN = $C0`).
- **Modyfikacje w kodzie**:
  - [scenes/title.asm](scenes/title.asm):
    - Dodano zmienne stanu animacji: `title_need_slide` (inicjalnie 1), `title_slide_active`, `title_slide_lines`, `title_slide_buf_idx`.
    - Dodano procedury: `build_slide_dlist`, `update_title_slide`, `title_finish_slide`.
    - W `title_init` dodano rozgałęzienie: jeśli `title_need_slide == 1`, flaga jest zerowana i uruchamiany jest slajd; jeśli 0, następuje bezpośrednia inicjalizacja.
    - W `title_run` zintegrowano krok animacji oraz obsługę natychmiastowego pominięcia po wciśnięciu FIRE.
  - [main.asm](main.asm):
    - Przeniesiono `icl 'scenes/title.asm'` do segmentu High RAM (`STUB_VRAM + 960 = $B3C0`) obok innych modułów scen (`scenes/top_scores.asm`, `scenes/gameover.asm`), zwalniając 530 bajtów w segmencie `CODE_ADDR` ($2800) i zapewniając 741 bajtów wolnego miejsca przed granicą `$4000`.
  - [tests/test_title_slide.py](tests/test_title_slide.py):
    - Dodano zestaw 6 testów py65 weryfikujących: flagę początkową, aktywację slajdu w `title_init`, pomijanie slajdu przy ponownym wejściu, krok animacji i podwójne buforowanie, zakończenie po 175 liniach oraz przerwanie przyciskiem FIRE.
- **Weryfikacja**:
  - `make xex check_memory`: asemblacja MADS bez błędów, walidacja mapy pamięci zakończona sukcesem (32.3% wolnego RAM, 0 nakładania segmentów).
  - `pytest tests/test_title_slide.py`: 6/6 testów zakończonych sukcesem.
  - `pytest tests/test_scene_flow.py`: 11/11 testów zakończonych sukcesem.

- **Zmiany w świecie gry**:
  - [world/project.yaml](world/project.yaml): Zaktualizowano i zoptymalizowano rozmieszczenie obiektów na planszach wioski (`VILLAGE_01`, `VILLAGE_03`, `VILLAGE_04`, `VILLAGE_05`, `VILLAGE_06`, `VILLAGE_07`) w Labirynt Studio.
  - [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json): Zaktualizowano mapę pamięci po kompilacji zmodyfikowanych danych świata (33.2% wolnego RAM).
- **Weryfikacja**:
  - `make all`: udana kompilacja świata do `gen/world_data.asm` oraz asemblacja MADS (31521 bajtów w XEX).
  - `make test`: wszystkie 173 testy py65 i testy jednostkowe zakończone sukcesem (100% passed).



## [2026-09-20] - Aktualizacja i poprawki obiektów na planszach świata (Map Improvements)
- **Zmiany w świecie gry**:
  - [world/project.yaml](world/project.yaml): Zaktualizowano i zoptymalizowano rozmieszczenie obiektów, przeszkód oraz elementów dekoracyjnych na planszach labiryntów (`FOREST_03`, `FOREST_04`, `FOREST_06`, `FOREST_07`, `FOREST_08`, `FOREST_09`) w Labirynt Studio.
  - [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json): Zaktualizowano mapę pamięci po kompilacji zmodyfikowanych danych świata (33.2% wolnego RAM).
- **Weryfikacja**:
  - `make all`: udana kompilacja świata do `gen/world_data.asm` oraz asemblacja MADS (31493 bajtów w XEX).
  - `make test`: wszystkie 173 testy py65 i testy jednostkowe zakończone sukcesem (100% passed).


## [2026-09-20] - Zliczanie pozostałej energii smoka na punkty (Bonus Countdown) po ukończeniu poziomu
- **Funkcjonalność**: Po ukończeniu poziomu (przewinięciu ogona `level_tail_cols == 0`), zanim zniknie ekran gry, pozostała energia smoka jest rytmicznie zliczana na punkty `SCORE` (8 punktów za każdy znak paska energii reprezentujący 8 poziomów energii), ze znikań znaków od góry/końca paska, dynamicznym odświeżaniem licznika punktów i dźwiękiem kliknięcia "click".
- **Wprowadzone modyfikacje**:
  - [engine/sound.asm](engine/sound.asm):
    - Dodano generator dźwięku kliknięcia na kanale 3 POKEY (`start_bonus_sound`, `update_bonus_sound`, `BONUS_CLICK_FRAMES = 2`, częstotliwość `AUDF3 = $0C`, czysty ton `AUDC3 = $AC`).
  - [engine/flame_collision.asm](engine/flame_collision.asm):
    - Dodano procedurę `add_score_8` realizującą 4-cyfrową arytmetykę dziesiętną BCD z propagacją przeniesień na dziesiątki, setki i tysiące, cappingiem do 9999 oraz natychmiastowym odświeżeniem cyfr wyniku w VRAM (`update_bottom_status`).
  - [scenes/game.asm](scenes/game.asm):
    - Zdefiniowano nowy podstan `SUBSTATE_BONUS_COUNTDOWN = 2` oraz stałe `BONUS_STEP_INTERVAL = 2` (tempo odliczania ~25 znaków/sek.) i `BONUS_POST_DELAY = 15` (pauza ~0.3s po wyzerowaniu).
    - Dodano procedury `start_bonus_countdown` i `update_bonus_countdown`: rytmiczne czyszczenie kolejnych znaków od `COUNTER_FULL - 1` w dół, wywołanie `add_score_8` oraz `start_bonus_sound`.
    - Po zakończeniu odliczania i krótkiej pauzie procedura automatycznie przechodzi do `advance_to_next_level`.
    - W `scroll_playfield_step`: po osiągnięciu `level_tail_cols == 0` następuje wywołanie `start_bonus_countdown` zamiast natychmiastowego przejścia.
    - W `update_energy_bar`: zablokowano ubytek energii podczas podstanu `SUBSTATE_BONUS_COUNTDOWN`.
    - W `game_run`: dodano obsługę gałęzi `@run_bonus_countdown` z wywołaniem kroków odliczania, dźwięku i animacji machania skrzydłami smoka w miejscu (`render_dragon`).
    - W `respawn_dragon` i `advance_to_next_level`: wyciszono rejestry kanału 3 POKEY (`AUDC3`, `AUDF3`) oraz wyzerowano `bonus_sound_timer`.
  - [tests/test_status_bar.py](tests/test_status_bar.py):
    - Dodano testy `test_add_score_8_bcd_increment`, `test_bonus_sound_emulation`, `test_update_bonus_countdown_emulation`.
  - [tests/test_scrolling.py](tests/test_scrolling.py):
    - Zaktualizowano testy `test_level_completion_and_victory_transition` oraz `test_advance_to_next_level_refills_energy_to_100_percent` do przejścia przez podstan odliczania energii.
- **Weryfikacja**:
  - `make all`: asemblacja i walidacja mapy pamięci bez błędów (33.3% wolnej pamięci RAM).
  - `make test`: wszystkie 173 testy py65 i testy jednostkowe zakończone wynikiem pozytywnym (100% passed).


## [2026-09-20] - Resetowanie stanu zniszczonych obiektów przy przejściu na nowy poziom
- **Problem**: Gdy smok niszczył obiekty ogniem, a następnie ginął, obiekty na bieżącym poziomie pozostawały zniszczone (poprawne zachowanie). Jednak po przejściu do nowego poziomu (`advance_to_next_level`), jeśli nowy poziom współdzielił identyfikatory ekranów z poprzednim poziomem, obiekty na tych ekranach nadal pozostawały zniszczone.
- **Wprowadzone modyfikacje**:
  - [scenes/game.asm](scenes/game.asm):
    - W procedurze `advance_to_next_level` dodano wywołanie `jsr init_flame_collision` przed `jsr init_level_screens`.
    - Spowodowało to wyzerowanie 256-bajtowej tablicy masek `screen_obj_destroyed` oraz rejestru `flame_m_pf`, co zapewnia świeży stan wszystkich ekranów (w tym współdzielonych) na nowym poziomie.
    - W procedurze `respawn_dragon` zachowano brak wywołania `init_flame_collision`, co gwarantuje zachowanie zniszczeń obiektów po śmierci w ramach tego samego poziomu.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Dodano test `test_destroyed_objects_persistence_across_death_vs_advance_level`, weryfikujący, że zniszczone obiekty zachowują swój stan po `respawn_dragon`, a po `advance_to_next_level` cała tablica `screen_obj_destroyed` jest w pełni czyszczona do zer.
  - [tests/test_secret_collision.py](tests/test_secret_collision.py):
    - Zaktualizowano `test_level1_screen_secret_persistence_and_game_init_restoration` do dynamicznego wyszukiwania sekretów na ekranie `TOLEM_01`, co zapobiega awarii testu w przypadku edycji mapy w edytorze poziomów (Labirynt Studio).
- **Weryfikacja**:
  - `make all`: asemblacja MADS i generowanie mapy pamięci zakończone sukcesem (kod 0).
  - `make test`: wszystkie 170 testów py65 i testów jednostkowych przeszły pomyślnie.


## [2026-09-20] - Naprawa obciętego tekstu zwycięstwa w gameover (Relokacja gameover.asm do High RAM)
- **Problem**: Na ekranie zwycięstwa (VICTORY) ostatnia linia wiersza wyświetlała się obcięta jako `"The Jabberwock"` zamiast pełnego `"The Jabberwock is spread!"`.
- **Przyczyna**: Moduł `scenes/gameover.asm` znajdował się w segmencie `LOW_CODE_ADDR` ($0800), który rozrósł się do adresu `$2009`. W efekcie struktura `win_txt_line4` (rozpoczynająca się od `$1FF0`) przekroczyła granicę `$2000` i weszła w bufor `PM_ADDR` ($2000–$27FF). Podczas czyszczenia bufora PMG w scenie tytułowej (`title.asm`), bajty `$2000–$2009` (zawierające tekst `"is spread!"`) były zerowane, co w kodach wewnętrznych ANTIC oznaczało znaki spacji.
- **Wprowadzone modyfikacje**:
  - [main.asm](main.asm):
    - Przeniesiono `scenes/gameover.asm` z bloku `LOW_CODE` do High RAM za segmentem `top_scores.asm` (`$B8F0–$BB25`).
    - Dodano asercję asemblera `.if * > PM_ADDR .error ... .endif` uniemożliwiającą naruszenie bufora PMG przez kod w Low RAM.
    - `LOW_CODE` kończy się teraz bezpiecznie pod adresem `$1DD3` (557 bajtów wolnej pamięci przed PMG).
  - [tests/test_scene_flow.py](tests/test_scene_flow.py):
    - Dodano test `test_gameover_victory_text_not_corrupted_by_pmg`, sprawdzający poprawność wszystkich 25 znaków 4. linii wiersza po czyszczeniu PMG w `title_init`.
  - [README.md](README.md), [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json):
    - Zaktualizowano tabelę mapy pamięci oraz liczbę testów (169 testów).
- **Weryfikacja**:
  - `make all`: asemblacja MADS i weryfikacja mapy pamięci zakończone sukcesem.
  - `make test`: wszystkie 169 testów py65 i testów jednostkowych przeszły pomyślnie.


## [2026-09-20] - Wydłużenie filtra kolizji blokujących (debouncingu) do 5 klatek
- **Cel**: Dalsze zmniejszenie agresywności kolizji smoka ze ścianami i przeszkodami blokującymi — kraksa następuje dopiero po zarejestrowaniu kolizji przez 5 kolejnych klatek animacji.
- **Wprowadzone modyfikacje**:
  - [scenes/game.asm](scenes/game.asm):
    - Zdefiniowano stałą `DRAGON_COLLISION_DEBOUNCE_FRAMES = 5`.
    - Zmodyfikowano zachowanie licznika `dragon_hit_pending`: przy wystąpieniu kolizji z PF0–PF2 licznik jest inkrementowany (do limitu 5). Test przeszkód blokujących `check_dragon_blocking_collision` i ewentualna kraksa są uruchamiane dopiero, gdy licznik osiągnie wartość 5.
    - W przypadku ustąpienia kolizji w dowolnej klatce (`ZP_TMP & $07 == 0`), licznik `dragon_hit_pending` jest natychmiast zerowany.
    - Kolizje z sekretami (`check_dragon_secret_collision`) pozostają natychmiastowe (od pierwszej klatki kontaktu).
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Zaktualizowano `test_dragon_crash_on_blocking_object` do weryfikacji 5-klatkowego cyklu (klatki 1–4: brak kraksy, licznik 1..4; klatka 5: kraksa `dragon_dying == 3`).
    - Zaktualizowano `test_dragon_single_frame_glance_forgiven` do weryfikacji wybaczenia kontaktu trwającego poniżej 5 klatek (klatki 1–3 kontakt, klatka 4 brak kolizji -> reset licznika do 0).
  - [tests/test_status_bar.py](tests/test_status_bar.py):
    - Zaktualizowano `test_check_dragon_crash_collisions_emulation` do testowania 5-klatkowego cyklu dla wszystkich masek kolorów PF0–PF2.
    - Zaktualizowano `test_check_dragon_collision_debouncing` do testowania wybaczenia 4-klatkowego muśnięcia oraz kraksy w 5. klatce.
- **Weryfikacja**:
  - `make all`: asemblacja i walidacja mapy pamięci zakończone sukcesem.
  - `make test`: wszystkie 168 testów jednostkowych i emulacyjnych py65 zakończone wynikiem pozytywnym.


## [2026-09-20] - Relokacja bufora STUB_VRAM do High RAM ($B000) po dodaniu nowego poziomu
- **Cel**: Rozwiązanie kolizji pamięci wynikającej ze zwiększenia rozmiaru `world_data` po dodaniu nowego poziomu (LEVEL 2 : Brillig Village), co spowodowało nałożenie się buforów świata ($6800-$8946) na dotychczasowy bufor tekstu `STUB_VRAM` ($8800).
- **Wprowadzone modyfikacje**:
  - [main.asm](main.asm):
    - Przeniesiono bufor tekstu `STUB_VRAM` z `$8800` na `$B000` (`$B000-$B3BF`, 960 B), a powiązany segment `scenes/top_scores.asm` na adres `$B3C0` (`$B3C0-$B8EF`, 1328 B).
    - Przestawiono deklarację segmentu czcionki tekstowej `org FONT_ADDR` ($5C00) przed listę wyświetlania `org DLIST_ADDR` ($6610), zapewniając ściśle rosnącą kolejność dyrektyw `org` w asemblacji.
    - Uzyskano 9913 bajtów (~9.7 KB) ciągłej wolnej pamięci RAM ($8947-$AFFF) na rozbudowę danych świata i kolejnych etapów gry, z zachowaniem 1808 bajtów bufora przed granicą pamięci OS ROM ($C000).
  - [scenes/top_scores.asm](scenes/top_scores.asm):
    - Zaktualizowano komentarz nagłówkowy wskazujący nowy adres bufora `STUB_VRAM` ($B000).
  - [tests/test_status_bar.py](tests/test_status_bar.py):
    - Zaktualizowano `test_advance_to_next_level_updates_bottom_status_level_number`, dynamicznie odczytując liczbę zdefiniowanych labiryntów z [world/project.yaml](world/project.yaml) zamiast stałej liczby 3 poziomów.
  - [README.md](README.md), [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json):
    - Uaktualniono tabelę mapy pamięci i stan testów (168 zautomatyzowanych testów).
- **Weryfikacja**:
  - `make all`: asemblacja MADS i walidacja mapy pamięci zakończona sukcesem (brak nakładania się segmentów).
  - `make test`: wszystkie 168 testów jednostkowych i emulacyjnych py65 przeszły pomyślnie.


## [2026-09-18] - Opcjonalny parametr nazwy gałęzi w workflow git-push
- **Cel**: Umożliwienie uruchamiania workflow `/git-push` bez podawania nazwy brancha — w przypadku braku parametru procedurę wykonuje się bezpośrednio na bieżącej aktywnej gałęzi.
- **Wprowadzone modyfikacje**:
  - [.agents/workflows/git-push.md](.agents/workflows/git-push.md):
    - Zmieniono wymóg parametru `<branch name>` na opcjonalny.
    - Zaktualizowano krok wyznaczania docelowej gałęzi (`git branch --show-current`), przełączając na podaną nazwę tylko, jeśli została jawnie określona.
    - Wskazano wypychanie (`git push -u origin <branch name>`) bieżącego brancha w przypadku braku parametru.

## [2026-09-18] - Mniej agresywne sprawdzanie kolizji ze ścianami i przeszkodami (1-klatkowe opóźnienie)
- **Cel**: Zmniejszenie agresywności kolizji smoka z przeszkodami i ścianami poprzez wprowadzenie 1-klatkowego filtra (debouncingu), zapobiegającego natychmiastowej śmierci przy 1-klatkowym muśnięciu krawędzi przeszkody.
- **Wprowadzone modyfikacje**:
  - [scenes/game.asm](scenes/game.asm):
    - Dodano zmienną stanu `dragon_hit_pending` (0 = brak oczekującej kolizji, 1 = kolizja zarejestrowana w poprzedniej klatce).
    - Zainicjalizowano/zresetowano `dragon_hit_pending = 0` w procedurach `init_game`, `advance_to_next_level` oraz `restart_level_after_death`.
    - Zmodyfikowano procedurę `check_dragon_collisions`:
      - Gdy brak kolizji z PF0–PF2 (`ZP_TMP & $07 == 0`), zmienna `dragon_hit_pending` jest zerowana.
      - Gdy występuje kolizja z PF0–PF2 (`ZP_TMP & $07 != 0`):
        - `check_dragon_secret_collision` nadal wykonuje się natychmiastowo w pierwszej klatce (aby uniknąć utraty sekretu przy dużej prędkości lotu).
        - Jeśli `dragon_hit_pending == 0`: ustawiana jest flaga `dragon_hit_pending = 1` i sprawdzanie przeszkód blokujących jest odraczane (brak kraksy w tej klatce).
        - Jeśli `dragon_hit_pending != 0`: kolizja występuje przez co najmniej 2 kolejne klatki -> wywoływane jest `check_dragon_blocking_collision`. W przypadku wykrycia przeszkody blokującej następuje zerowanie flag i przejście do `start_dragon_crash`.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Zaktualizowano `test_dragon_crash_on_blocking_object` do weryfikacji dwuklatkowego cyklu (klatka 1: brak kraksy i `dragon_hit_pending == 1`; klatka 2: potwierdzenie kolizji i `dragon_dying == 3`).
    - Dodano test `test_dragon_single_frame_glance_forgiven` weryfikujący, że 1-klatkowe muśnięcie przeszkody nie powoduje śmierci smoka, jeśli w kolejnej klatce kolizja ustąpi.
  - [tests/test_status_bar.py](tests/test_status_bar.py):
    - Zaktualizowano `test_check_dragon_crash_collisions_emulation` do testowania 2 kolejnych klatek kolizji dla masek kolorów PF0, PF1, PF2 oraz PF0+PF3.
    - Dodano test `test_check_dragon_collision_debouncing` sprawdzający oba scenariusze (muśnięcie 1-klatkowe bez zderzenia oraz 2-klatkowe zderzenie potwierdzone kraksą).
  - [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json):
    - Zaktualizowano mapę pamięci po ponownej asemblacji.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja MADS bez błędów i ostrzeżeń.
  - `make test`: wszystkie 168 testów jednostkowych i emulacyjnych py65 zakończone wynikiem pozytywnym (`168 passed in 9.97s`).

## [2026-09-18] - Aktualizacja dokumentacji README i celów w Makefile
- **Cel**: Uaktualnienie pliku `README.md` do stanu faktycznego projektu (mapa pamięci, liczba testów, opis stanów, narzędzia, struktura plików) oraz dodanie jawnego celu `assets` w `Makefile`.
- **Wprowadzone modyfikacje**:
  - [README.md](README.md):
    - Zaktualizowano liczbę testów jednostkowych i emulacyjnych z 145/143 na rzeczywiste 166.
    - Zaktualizowano tabelę mapy pamięci zgodnie z najnowszym raportem `docs/memory_map.txt` (rozmiary i granice segmentów `ENGINE`, `CODE`, `FONT`, `VRAM`, wolna pamięć RAM).
    - Dodano opisy `Text Compiler` (`scripts/compile_texts.py`) oraz `Release Helper & CI/CD Pipeline` (`scripts/release_helper.py`) do spisu treści oraz sekcji narzędzi wspomagających.
    - Zaktualizowano drzewo projektu o pliki w `texts/` (`game_over_fail.txt`, `game_over_success.txt`, `scroll.txt`, `title.txt`) oraz skrypt `release_helper.py`.
    - Uaktualniono opis stanów `STATE_INTRO` (2-sekundowy limit czasu do auto fade-out) oraz `STATE_GAME_OVER` (konfigurowalne teksty wiersza).
    - Skorygowano opis celów `make` w tabeli (w tym `make all`, `make assets`, `make data`).
  - [Makefile](Makefile):
    - Zdefiniowano jawny cel `assets: $(TITLE_BIN) $(DRAGON_ASM) $(TEXT_GEN_ASM)` wraz z dodaniem go do `.PHONY` i opisu w `make help`.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja MADS i wygenerowanie raportów pamięci.
  - `make test`: wszystkie 166 testów zakończone sukcesem.

- **Cel**: Dostosowanie rozmieszczenia obiektów na ekranie TOLEM_09 w definicji projektu świata oraz aktualizacja powiązanej mapy pamięci.
- **Wprowadzone modyfikacje**:
  - [world/project.yaml](world/project.yaml):
    - Usunięto obiekty kodu 208 na ekranie TOLEM_09.
  - [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json):
    - Przebudowano i zaktualizowano mapę pamięci po kompilacji.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja i walidacja mapy pamięci.
  - `make test`: 165 testów zakończonych wynikiem pozytywnym.

## [2026-09-18] - Uodpornienie testów kolizji płomienia i sekretów na zmiany w definicjach poziomów
- **Cel**: Wyeliminowanie sztywnych założeń w testach jednostkowych (`test_flame_collision.py`, `test_secret_collision.py`) dotyczących indeksów i współrzędnych obiektów na ekranie `FOREST_01`, aby zmiany dokonywane w edytorze poziomów (`world/project.yaml`) nie powodowały fałszywych błędów w testach.
- **Wprowadzone modyfikacje**:
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Dodano funkcję `find_object_idx_on_screen0` dynamicznie wyszukującą indeks obiektu w pamięci MPU na podstawie jego kodu i współrzędnych ekranowych, zamiast zahardkodowanego indeksu 21.
    - Zaktualizowano obliczanie przesunięcia bajtu i maski bitowej w `screen_obj_destroyed` na podstawie odnalezionego indeksu obiektu.
  - [tests/test_secret_collision.py](tests/test_secret_collision.py):
    - Zaimplementowano funkcję `find_secret_on_screen0` dynamicznie lokalizującą pierwszy dostępny obiekt typu `secret` na ekranie startowym dowolnego labiryntu z `project.yaml` oraz wyznaczającą współrzędne jego niepustego kafla.
    - Zaktualizowano testy `test_secret_metadata_and_bitmask`, `test_secret_collection_flow`, `test_secret_run_persistence_and_game_init_restoration`, `test_interactive_collection_flow` oraz `test_secret_and_interactive_collection_flow` do użycia dynamicznie wyznaczonego poziomu, ekranu i współrzędnych.
  - [docs/memory_map.txt](docs/memory_map.txt), [docs/memory_map.json](docs/memory_map.json):
    - Zaktualizowano mapę pamięci po kompilacji.
- **Weryfikacja**:
  - `make test`: wszystkie 165 testów zakończyło się wynikiem pozytywnym (`165 passed in 7.32s`).
  - Pliki w katalogu `world/` pozostały nienaruszone.

## [2026-09-18] - Dodanie cudzysłowów w poleceniach echo w Makefile
- **Cel**: Wyeliminowanie błędów składni powłoki Bash (`syntax error near unexpected token '('`) podczas wykonywania reguł `make` w runnerach GitHub Actions (gdzie komunikaty z nawiasami były parsowane jako składnia powłoki).
- **Wprowadzone modyfikacje**:
  - [Makefile](Makefile):
    - Ujęto wszystkie komunikaty `@echo` w cudzysłowy podwójne (`@echo "=== ... ==="`).
- **Weryfikacja**:
  - Weryfikacja wykonania poleceń `make` w środowisku Windows/Bash.

## [2026-09-18] - Naprawa kolejności budowania w release.yml oraz zależności celu test w Makefile
- **Cel**: Wyeliminowanie błędów w GitHub Actions wynikających z uruchamiania testów jednostkowych przed wygenerowaniem artefaktów (`jabberwocky.xex` oraz `gen/jabberwocky.lab`).
- **Wprowadzone modyfikacje**:
  - [.github/workflows/release.yml](.github/workflows/release.yml):
    - Rozdzielono połączony krok budowania i testów na dwa niezależne kroki: `Build Atari XEX` (wykonujący `make all` z weryfikacją wygenerowania pliku XEX) oraz `Run Tests` (wykonujący `make test`).
  - [Makefile](Makefile):
    - Dodano jawną zależność celu `test` od `$(XEX_OUT)` (`test: $(XEX_OUT)`), gwarantując asemblację projektu i utworzenie tablicy symboli `.lab` przed uruchomieniem `pytest`.
- **Weryfikacja**:
    - Weryfikacja pliku `Makefile` i składni workflow `.github/workflows/release.yml`.

## [2026-09-18] - Dodanie 2-sekundowego limitu czasu na ekranie Intro przed auto fade-out
- **Cel**: Umożliwienie automatycznego przejścia do fade-out na ekranie Intro po 2 sekundach od wyświetlenia wszystkich 4 linii wiersza, jeśli gracz nie naciśnie przycisku FIRE.
- **Wprowadzone modyfikacje**:
  - [scenes/intro.asm](scenes/intro.asm):
    - Zdefiniowano stałą `INTRO_WAIT_DELAY = 100` (2 sekundy przy 50 Hz PAL).
    - Dodano zmienną stanu `intro_wait_timer` inicjalizowaną w `intro_init` oraz ładowaną w `update_intro_fade` po osiągnięciu maksymalnej luminancji przez linię 4 (`FADE_MODE_WAIT`).
    - W `intro_run` dodano procedurę `@check_timeout` dekrementującą `intro_wait_timer` co klatkę w trybie `FADE_MODE_WAIT` i uruchamiającą płynne wygaszanie tekstu (`@trigger_fade_out`) po upływie 100 klatek.
    - Zachowano natychmiastowe wygaszanie przy naciśnięciu przycisku FIRE w dowolnym momencie.
  - [tests/test_scene_flow.py](tests/test_scene_flow.py):
    - Dodano test `test_intro_run_fire_triggers_immediate_fade_out` weryfikujący natychmiastowy fade-out po FIRE.
    - Dodano test `test_intro_run_wait_timeout_triggers_fade_out` weryfikujący odliczanie 100 klatek i auto fade-out w py65.
    - Dodano test `test_intro_fade_in_completion_initializes_wait_timer` weryfikujący inicjalizację licznika czasu w `update_intro_fade`.
- **Weryfikacja**:
  - `make all`: pomyślna kompilacja MADS i sprawdzenie mapy pamięci.
  - `pytest tests/test_scene_flow.py`: wszystkie 10 testów przeszło pomyślnie.

## [2026-09-18] - Aktualizacja wersji Pythona do 3.14 w release.yml
- **Cel**: Dostosowanie wersji środowiska Python w pipeline wydań GitHub Actions do lokalnej wersji projektu (Python 3.14).
- **Wprowadzone modyfikacje**:
  - [.github/workflows/release.yml](.github/workflows/release.yml):
    - Zmieniono `python-version: '3.12'` na `python-version: '3.14'`.
- **Weryfikacja**:
  - Walidacja składni pliku YAML workflow.

## [2026-09-18] - Wymuszenie konwencji Conventional Commits w workflow git-push
- **Cel**: Ścisłe egzekwowanie formatu Conventional Commits (`type(scope): description`) dla wszystkich commitów tworzonych przez workflow `/git-push`.
- **Wprowadzone modyfikacje**:
  - [.agents/workflows/git-push.md](.agents/workflows/git-push.md):
    - W krokach 3 i 5 zdefiniowano bezwzględny wymóg stosowania Conventional Commits w języku angielskim wraz z dozwolonymi typami (`feat`, `fix`, `refactor`, `perf`, `docs`, `test`, `chore`, `ci`, `build`) i przykładami.
- **Weryfikacja**:
  - Weryfikacja spójności reguł workflow w repozytorium.

## [2026-09-18] - Aktualizacja workflow git-push o wymagany parametr nazwy gałęzi
- **Cel**: Wymuszenie podawania nazwy gałęzi jako parametru workflow `/git-push <branch name>`, utworzenie lub przełączenie na gałąź przed commitem oraz wypchnięcie ze śledzeniem upstream (`git push -u origin <branch name>`).
- **Wprowadzone modyfikacje**:
  - [.agents/workflows/git-push.md](.agents/workflows/git-push.md):
    - Wprowadzono wymóg parametru `<branch name>` z blokadą wykonania przy jego braku.
    - Dodano krok tworzenia / przełączania gałęzi (`git checkout -b <branch name>`).
    - Zmieniono komendę wypychania na `git push -u origin <branch name>`.
- **Weryfikacja**:
  - Weryfikacja struktury i spójności workflow w repozytorium.

## [2026-09-18] - Dopasowanie koloru ramki do tła na ekranie GAME OVER
- **Cel**: Ujednolicenie koloru ramki ekranu (`COLOR4`/`COLBK`) z kolorem tła (`COLOR2`/`COLPF2`) na ekranie GAME OVER (zarówno przy przegranej, jak i wygranej).
- **Wprowadzone modyfikacje**:
  - [scenes/gameover.asm](scenes/gameover.asm):
    - Dla przegranej: ustawiono `COLOR4`/`COLBK` na `$32` (identycznie jak tło `COLOR2`/`COLPF2`).
    - Dla wygranej: ustawiono `COLOR4`/`COLBK` na `$C4` (identycznie jak tło `COLOR2`/`COLPF2`).
  - [tests/test_scene_flow.py](tests/test_scene_flow.py):
    - Dodano testy jednostkowe `test_gameover_init_border_matches_background_defeat` oraz `test_gameover_init_border_matches_background_victory` weryfikujące równość rejestrów tła i ramki w py65.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja MADS i wygenerowanie mapy pamięci.
  - `pytest tests/test_scene_flow.py -v`: wszystkie 7 testów zaliczonych.

## [2026-09-18] - Zwiększenie odstępów w dlist_top_scores po JABBERWOCKY i TOP SCORES
- **Cel**: Zwiększenie światła pionowego na ekranie TOP SCORES poprzez dodanie 8 pustych linii rastra ANTIC (`DL_BLANK8`) po tytule gry oraz po podtytule (wysokość całego ekranu wynosi teraz dokładnie standardowe 192 linie).
- **Wprowadzone modyfikacje**:
  - [main.asm](main.asm):
    - W `dlist_top_scores`: zamieniono `DL_BLANK2` po wierszu 0 ("JABBERWOCKY") na `DL_BLANK8`.
    - W `dlist_top_scores`: zamieniono `DL_BLANK4` po wierszu 1 ("TOP SCORES") na `DL_BLANK8`.
  - [tests/test_top_scores.py](tests/test_top_scores.py):
    - Zaktualizowano asercje w `test_top_scores_display_list_structure` do sprawdzania bajtów `$70` (`DL_BLANK8`) po wierszu 0 i wierszu 1.
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja MADS i generacja mapy pamięci.
  - `pytest tests/test_top_scores.py -v`: wszystkie 13 testów zaliczonych.

## [2026-09-18] - Wydzielenie tekstów GAME OVER (przegrana i wygrana) do folderu texts/
- **Cel**: Umożliwienie prostej edycji tekstów przegranej i wygranej poprzez wydzielenie ich do osobnych plików tekstowych w folderze `texts/` oraz automatyczne kompilowanie do asemblera z automatycznym centrowaniem linii.
- **Wprowadzone modyfikacje**:
  - [texts/game_over_fail.txt](texts/game_over_fail.txt):
    - Utworzono plik źródłowy z tekstem dla przegranej (4 wersy).
  - [texts/game_over_success.txt](texts/game_over_success.txt):
    - Utworzono plik źródłowy z tekstem dla wygranej (4 wersy).
  - [scripts/compile_texts.py](scripts/compile_texts.py):
    - Dodano ogólną funkcję `compile_lines_text` kompilującą plik tekstowy do etykiet `{prefix}_line1..N` (z dopełnieniem pustych linii do minimum 4).
    - Skompilowano `game_over_fail.txt` do `gen/game_over_fail_text.asm` (etykiety `gover_txt_line*`).
    - Skompilowano `game_over_success.txt` do `gen/game_over_success_text.asm` (etykiety `win_txt_line*`).
  - [Makefile](Makefile):
    - Zaktualizowano cel `TEXT_GEN_ASM` o nowe pliki `$(GEN_DIR)/game_over_fail_text.asm` i `$(GEN_DIR)/game_over_success_text.asm`.
  - [scenes/gameover.asm](scenes/gameover.asm):
    - Dodano procedurę `print_centered_line`, która automatycznie wylicza kolumnę centrowania `Y = (40 - len) / 2` dla dowolnej długości tekstu.
    - Zastąpiono wpisany na sztywno tekst dyrektywami `icl 'gen/game_over_fail_text.asm'` i `icl 'gen/game_over_success_text.asm'`.
  - [tests/test_compile_texts.py](tests/test_compile_texts.py):
    - Dodano test jednostkowy `test_compile_lines_text_game_over`.
- **Weryfikacja**:
  - `make all`: bezbłędna kompilacja MADS (30537 bajtów XEX) i generacja mapy pamięci.
  - `pytest tests/test_compile_texts.py -v`: 7 testów kompilatora tekstu zaliczonych.
  - `pytest tests/test_scene_flow.py tests/test_top_scores.py -v`: 18 testów emulacyjnych py65 zaliczonych.

## [2026-09-18] - Aktualizacja tekstu wygranej (VICTORY) na wiersz Jabberwocky
- **Cel**: Zmiana tekstu wyświetlanego po ukończeniu gry (wygrana) na ekranie GAME OVER na 4-wersowy utwór poetycki.
- **Wprowadzone modyfikacje**:
  - [scenes/gameover.asm](scenes/gameover.asm):
    - Zaktualizowano ciągi tekstowe `win_txt_line1`–`win_txt_line4`:
      - Linia 1: `The vorpal blade shatters,` (długość 26, wiersz X=8, kolumna Y=7)
      - Linia 2: `The frabjous sun sets red,` (długość 26, wiersz X=10, kolumna Y=7)
      - Linia 3: `The foe lies in tatters,` (długość 24, wiersz X=12, kolumna Y=7)
      - Linia 4: `The Jabberwock is spread!` (długość 25, wiersz X=14, kolumna Y=7)
    - Zaktualizowano procedurę wypisywania tekstu wygranej do 4 wywołań `print_at` z wyrównaniem do lewego marginesu strofy (kolumna 7) i wycentrowaniem pionowym (wiersze 8, 10, 12, 14).
- **Weryfikacja**:
  - `make all`: bezbłędna asemblacja MADS (30534 bajty XEX) i pomyślna generacja mapy pamięci.
  - `pytest tests/test_scene_flow.py -v`: testy przejścia stanów zaliczone.
  - `pytest tests/test_top_scores.py -v`: testy tabeli wyników zaliczone.

## [2026-09-18] - Aktualizacja tekstu przegranej (GAME OVER) na wiersz Jabberwocky
- **Cel**: Zmiana tekstu wyświetlanego po przegranej walce na ekranie GAME OVER na 4-wersowy utwór poetycki.
- **Wprowadzone modyfikacje**:
  - [scenes/gameover.asm](scenes/gameover.asm):
    - Zaktualizowano ciągi tekstowe `gover_txt_line1`–`gover_txt_line4`:
      - Linia 1: `Twas brillig, the beast fell,` (długość 29, wiersz X=8, kolumna Y=5)
      - Linia 2: `The vorpal blade bit deep,` (długość 26, wiersz X=10, kolumna Y=7)
      - Linia 3: `No more the flames swell,` (długość 25, wiersz X=12, kolumna Y=7)
      - Linia 4: `The Jabberwock shall sleep.` (długość 27, wiersz X=14, kolumna Y=6)
    - Zaktualizowano procedurę wypisywania tekstu, rozszerzając ją do 4 wywołań `print_at` z zachowaniem centrowania pionowego i poziomego.
- **Weryfikacja**:
  - `make all`: bezbłędna asemblacja MADS (30516 bajtów XEX) i pomyślna generacja mapy pamięci.
  - `pytest tests/test_scene_flow.py -v`: wszystkie testy przejścia stanów zaliczone.
  - `pytest tests/test_top_scores.py -v`: wszystkie testy zaliczone.

## [2026-09-18] - Automatyczna aktualizacja wersji w texts/scroll.txt podczas wydania
- **Cel**: Automatyczne podbijanie numeru wersji w pasku przewijanym ekranu tytułowego ([texts/scroll.txt](texts/scroll.txt)) podczas tworzenia wydania i commitowanie zmiany do gałęzi `main`.
- **Wprowadzone modyfikacje**:
  - [scripts/release_helper.py](scripts/release_helper.py):
    - Dodano funkcję `update_scroll_version` wyszukującą i podmieniającą wzorzec `version X.Y.Z` w [texts/scroll.txt](texts/scroll.txt) z zachowaniem formatu tekstu i dopełniających spacji.
    - Dodano flagi CLI `--update-scroll`, `--scroll-file` oraz opcję `--version` do wywołania w trybie standalone.
  - [.github/workflows/release.yml](.github/workflows/release.yml):
    - Do kroku `Analyze Conventional Commits & Determine Version` dodano flagę `--update-scroll`.
    - Dodano krok `Commit & Push updated scroll.txt to main` (`git push origin HEAD:main`), który po pomyślnym przejściu testów i budowaniu XEX commituje zaktualizowany plik z flagą `[skip ci]`.
    - W logach decyzji o wydaniu dodano podgląd zaktualizowanego [texts/scroll.txt](texts/scroll.txt).
  - [tests/test_release_helper.py](tests/test_release_helper.py):
    - Dodano testy jednostkowe `test_update_scroll_version`, `test_update_scroll_version_no_pattern` oraz `test_update_scroll_version_nonexistent`.
- **Weryfikacja**:
  - `pytest tests/test_release_helper.py -v`: 13 testów zaliczonych pomyślnie.
  - Test działania CLI w trybie standalone na [texts/scroll.txt](texts/scroll.txt).

## [2026-09-18] - Dostosowanie workflow wydawania (Release on PR Merge) i skryptu release_helper
- **Cel**: Przygotowanie i poprawienie automatycznego procesu wydań GitHub Actions (Conventional Commits, semver, tworzenie GitHub Release z plikiem `jabberwocky.xex`).
- **Wprowadzone modyfikacje**:
  - [.github/workflows/release.yml](.github/workflows/release.yml):
    - Usunięto flagę `--update-title` przy wywołaniu `scripts/release_helper.py`.
    - Usunięto zbędny i szkodliwy krok commitowania `texts/title.txt` do `main`.
    - Usunięto zbędny krok instalacji narzędzi ASAP i rmt2atasm.
    - Dodano krok `make test` przed `make all` w procedurze budowania wydania.
  - [scripts/release_helper.py](scripts/release_helper.py):
    - Ustawiono poprawny szablon tytułu wydania na `Jabberwocky {new_tag}`.
    - Usunięto nieużywaną funkcję `update_title_version` i powiązane argumenty CLI.
  - [tests/test_release_helper.py](tests/test_release_helper.py):
    - Usunięto test dla `update_title_version`.
    - Dodano asercję weryfikującą poprawny tytuł wydania `Jabberwocky vX.Y.Z`.
- **Weryfikacja**:
  - `pytest tests/test_release_helper.py -v`: wszystkie 10 testów helpera zaliczone pomyślnie.
  - Walidacja składni YAML pliku `.github/workflows/release.yml`.

## [2026-09-18] - Aktualizacja domyślnych wyników na liście TOP SCORES (150..10)
- **Cel**: Dostosowanie domyślnej tabeli najlepszych wyników do skali punktacji w grze (najwyższy wynik: 150, najniższy wynik: 10).
- **Wprowadzone modyfikacje**:
  - [scenes/top_scores.asm](scenes/top_scores.asm):
    - Zaktualizowano 10 wpisów w tabeli `hs_scores` do wartości dziesiętnych: 150, 130, 110, 100, 80, 60, 50, 30, 20, 10 (odpowiednio `0150`..`0010`).
  - [tests/test_top_scores.py](tests/test_top_scores.py):
    - Dostosowano asercje sortowania, progów kwalifikacji oraz przesunięć wyników do nowego zakresu (150 na pozycji #1, 10 na pozycji #10).
- **Weryfikacja**:
  - `make all`: pomyślna asemblacja MADS i weryfikacja mapy pamięci.
  - `pytest tests/test_top_scores.py`: wszystkie 13 testów py65 zaliczone pomyślnie.


## [2026-09-17] - Poprawka detekcji kolizji obiektów w trybie ogona poziomu (tail mode)
- **Cel**: Rozwiązanie problemu braku zbierania obiektów i znajdziek (np. chłopa `code: 197` przy `packed_xy: 114` na ostatnim ekranie `FOREST_09`) znajdujących się w prawej części ekranu podczas przewijania końcowego ogona labiryntu.
- **Przyczyna usterki**: Po zakończeniu strumieniowania 40 kolumn ostatniego ekranu labiryntu silnik przechodził w tryb ogona (`level_tail_cols = 48..1`), a zmienna `incoming_col_idx` pozostawała na stałe równa `0`. W procedurach `check_dragon_secret_collision` i `check_flame_object_collision` pozycję ekranu w VRAM obliczano jako `fc_vram_col0 = 8 - incoming_col_idx = 8`, przez co obiekty z $X \ge 2$ były traktowane jak leżące daleko poza ekranem z prawej strony ($X_{\text{vram}} \ge 10$) i pomijane.
- **Wprowadzone modyfikacje**:
  - [engine/flame_collision.asm](engine/flame_collision.asm):
    - W `check_dragon_secret_collision`: dodano gałąź dla `level_tail_cols > 0` obliczającą rzeczywisty offset VRAM ekranu `fc_vram_col0 = level_tail_cols - 40` (oraz pomijanie ekranu po całkowitym opuszczeniu kolumny 8 smoka, gdy `level_tail_cols < 9`).
    - W `check_flame_object_collision`: dodano analogiczne obliczenie `fc_vram_col0 = level_tail_cols - 40` dla ogona (pomijanie, gdy `level_tail_cols < 11`).
  - [tests/test_secret_collision.py](tests/test_secret_collision.py):
    - Dodano test integracyjny py65 `test_tail_mode_collects_interactive_object_197` weryfikujący poprawność zebrania obiektu 197 na `FOREST_09` podczas fazy ogona (`level_tail_cols = 12`), zaliczenie punktów (+5) oraz dodatkowego życia (+1).
  - [docs/memory_map.txt](docs/memory_map.txt) i [docs/memory_map.json](docs/memory_map.json):
    - Zaktualizowano raport pamięci (30475 bajtów, 35.2% wolnego RAM-u).
- **Weryfikacja**:
  - `make all`: bezbłędna kompilacja MADS.
  - `make test`: wszystkie 146 testów zaliczone (`146 passed in 24.48s`).

## [2026-09-17] - Reorganizacja poziomów świata oraz dynamiczne indeksowanie labiryntów w testach
- **Cel**: Dostosowanie kolejności poziomów gry (Poziom 1: Krzaki Wytępy, Poziom 2: Błonia Tolemu, Poziom 3: Chmurny Gród), dodanie nowych ekranów labiryntów oraz uelastycznienie testów kolizji.
- **Wprowadzone modyfikacje**:
  - [world/project.yaml](world/project.yaml):
    - Zmieniono kolejność poziomów: `LEVEL_01` (Krzaki Wytępy, ekrany `FOREST_01`–`09`), `LEVEL_02` (Błonia Tolemu, ekrany `TOLEM_01`–`08`), `LEVEL_03` (Chmurny Gród, ekrany `CITY_01`–`08`).
    - Dodano ekrany `TOLEM_08` i `TOLEM_09` oraz zaktualizowano obiekty na ekranach `CITY_02`, `CITY_03`, `CITY_05`, `TOLEM_03`.
  - [world/objects.yaml](world/objects.yaml):
    - Zaktualizowano definicje właściwości obiektów.
  - [tests/test_flame_collision.py](tests/test_flame_collision.py):
    - Dodano funkcję `get_forest_level_idx(project_root)` do dynamicznego odpytywania numeru poziomu zawierającego `FOREST_01`.
    - Zaktualizowano sprawdzany indeks zniszczonego obiektu na ekranie `FOREST_01` na indeks 21 (maska `0x20`).
  - [tests/test_secret_collision.py](tests/test_secret_collision.py):
    - Dodano funkcję `get_forest_level_idx(project_root)` do dynamicznego pobierania indeksu poziomu zawierającego `FOREST_01`.
  - [docs/memory_map.txt](docs/memory_map.txt) i [docs/memory_map.json](docs/memory_map.json):
    - Zaktualizowano raport pamięci po rekompilacji (30439 bajtów kodu/danych, 35.3% wolnej pamięci RAM).
- **Weryfikacja**:
  - `make all`: bezbłędna asemblacja MADS i walidacja pamięci.
  - `make test`: wszystkie 145 testów py65/pytest zaliczone pomyślnie (`145 passed in 8.95s`).

## [2026-09-17] - Rozszerzenie odstępów w liście TOP SCORES (DL_BLANK4) oraz ujednolicenie koloru tła i ramki
- **Cel**: Dalsze zwiększenie czytelności tabeli `TOP SCORES` poprzez zwiększenie odstępów między wierszami wyników do 4 pustych linii rastra ANTIC (`DL_BLANK4`) oraz ujednolicenie koloru tła (`COLOR2`/`COLPF2`) z kolorem ramki (`COLOR4`/`COLBK` = `$70`).
- **Wprowadzone modyfikacje**:
  - [main.asm](main.asm):
    - W `dlist_top_scores` zastąpiono `DL_BLANK2` instrukcjami `DL_BLANK4` pomiędzy każdym z 10 wierszy wyników graczy oraz ustawiono 2 linie `DL_BLANK8` na górnym marginesie (łączna wysokość rastra ekranu: 182 linie, idealnie w bezpiecznym oknie 192 linii).
  - [scenes/top_scores.asm](scenes/top_scores.asm):
    - W `top_scores_init` ustawiono kolor tła `COLOR2` / `COLPF2` na `$70`, uzyskując jednolite, spójne niebieskie tło z ramką.
  - [tests/test_top_scores.py](tests/test_top_scores.py):
    - Zaktualizowano `test_top_scores_display_list_structure` do weryfikacji instrukcji `DL_BLANK4` ($30) pomiędzy wierszami wyników.
    - Zaktualizowano `test_top_scores_init_activates_dlist_and_renders_rows` do weryfikacji spójnego koloru `$70` dla `COLOR2`, `COLPF2`, `COLOR4`, `COLBK`.
- **Weryfikacja**:
  - `make all`: bezbłędna kompilacja, walidacja [docs/memory_map.txt](docs/memory_map.txt) bez kolizji (DLIST: $6610-$676D, 350 B, 146 B wolnego do granicy 1 KB, 36.0% wolnego RAM).
  - `make test`: 145/145 testów py65/pytest zakończonych sukcesem (`145 passed in 5.61s`).

## [2026-09-17] - Implementacja tabeli TOP SCORES oraz wprowadzania 5-znakowego imienia joystickiem (ENTER NAME)
- **Cel**: Dodanie nowego systemu najlepszych wyników (Top 10 High Scores) po zakończeniu rozgrywki, z pełnym zachowaniem dotychczasowego stanu `GAME OVER`.
- **Architektura przepływu stanów**:
  - `GAMEPLAY` -> `GAME OVER` (100% zachowany stan, wiersz i komunikaty) -> po naciśnięciu FIRE -> `TOP SCORES` -> (jeśli wynik > 10. miejsca -> `ENTER NAME` -> zapis wyniku i powrót do `TOP SCORES`) -> po naciśnięciu FIRE -> `TITLE SCREEN`.
- **Wprowadzone modyfikacje**:
  - [scenes/top_scores.asm](scenes/top_scores.asm):
    - Nowy moduł umieszczony w High RAM (`$8BC0+`, po `STUB_VRAM`), obsługujący dwa stany: `STATE_TOP_SCORES` (4) oraz `STATE_ENTER_NAME` (5).
    - Tabela 10 wyników w formacie SoA: `hs_scores` (10 x 4 bajty dziesiętne 0..9) oraz `hs_names` (10 x 5 znaków w kodach wewnętrznych ekranu Atari).
    - Domyślne wyniki (0500..0020) z tematycznymi nazwami (`DRACO`, `WITCH`, `VORPL`, `JABBY`, `BANDR`, `JUBJB`, `BOROG`, `MOME `, `SLITH`, `TOVES`).
    - Procedura `check_score_qualified`: rygorystyczne porównanie `SCORE > hs_scores[9]` (wyniki równe nie kwalifikują się).
    - Procedura `compare_score_entry`: 4-bajtowe porównanie bez naruszania rejestru X.
    - Procedura `insert_high_score`: lokalizacja indeksu wstawienia (0..9), przesuwanie w dół wpisów 8..X do 9..X+1 z odrzuceniem starego 10. wyniku, wpisanie nowego wyniku i imienia.
    - Procedura `draw_name_field`: wyświetlanie 5-literowego pola `[ A A A A A ]` z wyróżnieniem aktywnego znaku odwróconym wideo (`ora #$80`).
    - Procedura `enter_name_run`: obsługa joysticka 0 (`STICK0`) — GÓRA/DÓŁ: zmiana znaku w alfabecie (`A`..`Z`, `0`..`9`, spacja), LEWO/PRAWO: przesunięcie pozycji kursora (0..4), FIRE: zatwierdzenie imienia, zapisanie do tabeli i powrót do `TOP SCORES`.
    - Zabezpieczenie przed podwójnym dodaniem: flaga `score_processed` czyszczona dopiero przy powrocie do ekranu tytułowego.
  - [main.asm](main.asm):
    - Zdefiniowano `STATE_TOP_SCORES = 4` oraz `STATE_ENTER_NAME = 5`.
    - Zaktualizowano tablice skoków `scene_init_tbl` i `scene_run_tbl` o procedury `top_scores_init/run` i `enter_name_init/run`.
    - Dołączono `scenes/top_scores.asm` pod adresem `STUB_VRAM + 960` (`$8BC0+`).
  - [scenes/gameover.asm](scenes/gameover.asm):
    - W procedurze `gameover_run` zmieniono cel przejścia po naciśnięciu FIRE z `STATE_TITLE` na `STATE_TOP_SCORES`. Cała reszta modułu (treści, kolory zwycięstwa/porażki, efekty) pozostała nienaruszona.
  - [tests/test_top_scores.py](tests/test_top_scores.py):
    - Dodano zestaw 11 testów emulacyjnych py65 weryfikujących: symbole, domyślne sortowanie tabeli, logikę kwalifikacji, wstawianie na 1., środkową i ostatnią pozycję, sterowanie joystickiem oraz pełny cykl przejść.
  - [tests/test_scene_flow.py](tests/test_scene_flow.py):
    - Zaktualizowano testy przejścia z `GAME OVER` do `STATE_TOP_SCORES` i dalej do `STATE_TITLE`.
  - [README.md](README.md):
    - Zaktualizowano maszynę stanów, diagram pętli, strukturę katalogów, mapę pamięci i liczbę testów (143 testy).
  - Weryfikacja: `make all` zakończone sukcesem, walidacja pamięci w [docs/memory_map.txt](docs/memory_map.txt) bez kolizji (36.2% wolnej pamięci), 143/143 testy zaliczone pomyślnie.

## [2026-09-17] - Aktualizacja układu obiektów i ekranów w definicji świata gry
- **Modyfikacje**:
  - [world/project.yaml](world/project.yaml): Zaktualizowano definicje obiektów na ekranach `CITY_01`–`CITY_08` poziomu 1 (`LEVEL_01 : Chmurny Gród`) za pomocą Labirynt Studio.
  - Rekompilacja struktur SoA danych świata (`gen/world_data.asm` oraz `gen/world_obj_tiles.asm`) przez [scripts/labirynt_builder.py](scripts/labirynt_builder.py).
  - Weryfikacja: pomyślna asemblacja (`make all`), brak kolizji pamięci w [docs/memory_map.txt](docs/memory_map.txt) oraz 132 testy zaliczone pomyślnie (`132 passed`).

## [2026-09-17] - Zmiana kolejności scen: Jednorazowe Intro na starcie gry i bezpośredni Title Screen po Game Over
- **Cel**: Po uruchomieniu gry użytkownik najpierw widzi scenę wprowadzającą z wierszem (Intro), która wyświetla się jednorazowo. Po jej zakończeniu następuje przejście do ekranu tytułowego (Title Screen), skąd przycisk FIRE uruchamia bezpośrednio grę. Po stanie GAME OVER powrót następuje bezpośrednio do ekranu tytułowego (Intro nie jest już pokazywane).
- **Wprowadzone modyfikacje**:
  - [main.asm](main.asm):
    - W procedurze inicjalizacji maszyny stanów zmieniono stan początkowy z `STATE_TITLE` na `STATE_INTRO` (`lda #STATE_INTRO; sta game_state`).
    - Zaktualizowano domyślną wartość zmiennej `game_state dta STATE_INTRO`.
  - [scenes/intro.asm](scenes/intro.asm):
    - W procedurze `intro_run` po zakończeniu wygaszania tekstu (`intro_fade_mode == FADE_MODE_DONE`) w podprocedurze `@transition_title` zmieniono stan docelowy z `STATE_GAME` na `STATE_TITLE` (`lda #STATE_TITLE; sta game_state`).
  - [scenes/title.asm](scenes/title.asm):
    - W procedurze `title_run` po naciśnięciu przycisku FIRE zmieniono stan docelowy z `STATE_INTRO` na `STATE_GAME` (`lda #STATE_GAME; sta game_state`).
  - [scenes/gameover.asm](scenes/gameover.asm):
    - Zweryfikowano procedurę `gameover_run` — po naciśnięciu FIRE poprawnie przełącza stan na `STATE_TITLE` (`lda #STATE_TITLE; sta game_state`), co w połączeniu ze zmianą w `title_run` całkowicie omija Intro przy powrocie z końca gry.
  - [tests/test_scene_flow.py](tests/test_scene_flow.py):
    - Dodano dedykowany zestaw 5 testów py65 weryfikujących: stan początkowy `STATE_INTRO`, przejście z Intro do Title, przejście z Title do Game, powrót z Game Over do Title oraz pełną pętlę potwierdzającą brak ponownego wejścia do Intro.
  - [README.md](README.md):
    - Zaktualizowano opis i diagram maszyny stanów oraz liczbę testów (132 testy).
  - Weryfikacja: `make all` oraz pełen zestaw 132 testów (`pytest tests`) zakończone sukcesem.

## [2026-09-17] - Aktualizacja dokumentacji projektu (README.md)
- **Zakres weryfikacji**: Przegląd pliku [README.md](README.md) pod kątem zgodności z aktualną architekturą silnika, potokiem budowania, alokacją pamięci oraz stanem testów.
- **Wprowadzone aktualizacje**:
  - **Cechy silnika i architektura**: Dodano opisy podwójnego buforowania VRAM (`GAME_ACTION_VRAM` / `GAME_ACTION_VRAM_B`), synchronizacji przełączania LMS w VBLANK, odroczonego wypiekania ekranu (`deferred screen baking`), szybkiej detekcji kolizji smoka ($O(1)$ w oparciu o siatkę `BLOCKING_VRAM`), niszczenia obiektów zianiem ognia (`check_flame_object_collision`), zbierania sekretów ze śledzeniem w maskach bitowych (`check_dragon_secret_collision`), animowanych zestawów znaków oraz podsystemu audio POKEY (`engine/sound.asm`).
  - **Struktura projektu**: Dodano brakujące katalogi i moduły w drzewie plików: `engine/` (`flame_collision.asm`, `level_name.asm`, `charset_anim.asm`, `sound.asm`), `chars/` (`animated.json`, `rotated.json`), skrypty generatorów `gen_animated_charset.py` i `gen_rotated_charset.py` oraz zaktualizowano zakres strony zerowej (`$80`–`$89`).
  - **Narzędzia wspomagające**: Rozszerzono opis `Labirynt Builder` o generowanie tablic kafli składowych `gen/world_obj_tiles.asm` oraz dodano sekcję generatorów animacji i obrotów znaków.
  - **Mapa pamięci**: Zaktualizowano tabelę alokacji pamięci na podstawie aktualnego raportu [docs/memory_map.txt](docs/memory_map.txt) (w tym segment `ENGINE` `$080B`–`$1FA9`, bufor `BLOCKING_VRAM`, bufor VRAM B, segment czcionek i danych świata `$6800`–`$85C4`).
  - **Zestaw testów**: Zaktualizowano liczbę testów z 52 do **127 zautomatyzowanych testów** py65/pytest oraz zaktualizowano listę weryfikowanych obszarów (w tym kolizje, wypiekanie buforów, odnawianie energii smoka).
  - Weryfikacja: `make all` oraz pełny przebieg testów `pytest` (127 passed) bez błędów.

## [2026-09-17] - Naprawa natychmiastowej ponownej śmierci smoka po restarcie poziomu (Energy Respawn Race Condition)
- **Problem**: Po wyczerpaniu energii smoka i zakończeniu procedury śmierci (fade + explosion), poziom restartował się od nowa, jednak natychmiast na starcie uruchamiała się kolejna procedura śmierci, powodując utratę kolejnego życia.
- **Przyczyna**:
  - W procedurze `respawn_dragon` w [scenes/game.asm](scenes/game.asm) flaga `dragon_dying` była zerowana (`sta dragon_dying`) na samym początku, podczas gdy licznik energii `COUNTER_FULL` miał wciąż wartość `0` (uzupełnienie energii `init_energy_bar` znajdowało się dopiero pod koniec procedury, po długotrwałym pieczeniu ekranów w `init_level_screens`).
  - W przerwaniu VBLANK `vblank_game` procedura `update_energy_bar` działała nieustannie (nawet na ekranie nazwy poziomu `SUBSTATE_LEVEL_NAME`), nie weryfikując podstanu gry. W momencie gdy przerwanie VBLANK trafiło w okno pomiędzy wyzerowaniem `dragon_dying` a odnowieniem energii, `update_energy_bar` wykrywał `COUNTER_FULL == 0` i natychmiast wywoływał `start_dragon_death`, ustawiając `dragon_dying = 1` zanim poziom zdążył wystartować.
  - Ponadto w przerwaniu VBLANK brakowało blokady sprawdzania kolizji i poboru energii na ekranie nazwy poziomu (`show_level_name_screen`).
- **Rozwiązanie ([scenes/game.asm](scenes/game.asm), [tests/test_status_bar.py](tests/test_status_bar.py))**:
  - W procedurach `respawn_dragon` oraz `advance_to_next_level` w [scenes/game.asm](scenes/game.asm) natychmiast na wejściu przełączono podstan gry `game_substate = SUBSTATE_LEVEL_NAME` oraz przesunięto odnawianie energii `init_energy_bar` i `calc_energy_frames` na sam początek, przed wyzerowaniem flagi `dragon_dying`.
  - W procedurze VBLANK `vblank_game` dodano warunek `lda game_substate; cmp #SUBSTATE_PLAYING; bne @skip_gameplay_vbl`, dzięki czemu procedury sprawdzania kolizji (`check_dragon_collisions`, `check_flame_object_collision`) oraz ubytku energii (`update_energy_bar`) są aktywne wyłącznie podczas właściwego lotu na planszy.
  - W pętli `game_run` dodano zabezpieczenie pomijające renderowanie klatki gry, gdy po zakończeniu sekwencji śmierci nastąpiło przełączenie na podstan nazwy poziomu.
  - W [tests/test_status_bar.py](tests/test_status_bar.py) dodano test `test_respawn_after_energy_depletion_prevents_immediate_re_death`, weryfikujący poprawny przebieg respawnu po ubytku energii i odporność na przerwania VBLANK.
  - Wszystkie 127 testów py65 zakończone sukcesem (`127 passed`), mapa pamięci w pełni poprawna.

## [2026-09-17] - Eliminacja szarpnięcia przy przejściu między ekranami poprzez odroczone pieczenie bufora (Deferred Bake)
- **Problem**: Podczas lotu smoka w prawo, dokładnie w momencie przejścia między kolejnymi ekranami labiryntu (co 40 kroków koarsowych po zapełnieniu bufora strumieniowania), pojawiało się widoczne szarpnięcie / chwilowe przycięcie animacji (stutter).
- **Przyczyna**:
  - W momencie zakończenia strumieniowania kolumn 0..39 (`incoming_col_idx == 40`), procedura `scroll_playfield_step` wywoływała bezpośrednio `setup_incoming_screen_ptr`, która natychmiast synchronicznie uruchamiała `bake_screen` (~3000–6000 cykli CPU: czyszczenie 880 bajtów VRAM i BLK oraz renderowanie obiektów).
  - Ponieważ w tej samej klatce wykonywała się już procedura `shift_vram_left` (~4900 cykli CPU), łączny czas pracy CPU w klatce przejścia ekranów sięgał 9000–12000 cykli (80–105 linii rastra). Powodowało to przekroczenie budżetu klatki, kolizję z przerwaniem DLI oraz opóźnienie obsługi VBLANK (`vram_swap_pending`), co skutkowało pominięciem lub przesunięciem klatki i widocznym szarpnięciem.
- **Rozwiązanie ([scenes/game.asm](scenes/game.asm), [tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Wprowadzono mechanizm odroczonego wypiekania nowego ekranu z flagą `bake_pending` (1 = oczekuje na wypiek).
  - W procedurze `setup_incoming_screen_ptr` usunięto bezpośrednie wywołanie `bake_screen`, zastępując je ustawieniem flagi `bake_pending = 1`.
  - Wprowadzono nową procedurę `execute_pending_bake` wywoływaną na początku pętli głównej `game_run`.
  - Wypiek nowego ekranu (`bake_screen`) następuje w klatce K+1 (zaraz po przejściu), w której akumulator przewijania (`scroll_accum`) nie osiąga progu koarsowego ($0400), dzięki czemu kosztowne operacje `shift_vram_left` i `bake_screen` nigdy nie wykonują się w tej samej klatce.
  - W procedurze `init_level_screens` dodano synchroniczne wywołanie `execute_pending_bake`, zapewniając natychmiastowe wypieczenie ekranu 1 podczas startu/respawnu przed prefillem kolumn 44..47.
  - Dodano testy w [tests/test_scrolling.py](tests/test_scrolling.py) weryfikujące obecność symboli `BAKE_PENDING` i `EXECUTE_PENDING_BAKE` oraz poprawne odroczenie wypieku i wykonanie w wolnej klatce.
  - Wszystkie 126 testów py65 zakończone sukcesem (`126 passed`), mapa pamięci w pełni zweryfikowana.

## [2026-09-16] - Likwidacja szarpania obrazu (Jitter) poprzez synchronizację fazową HSCROL i LMS w VBLANK
- **Problem**: Po wdrożeniu podwójnego buforowania VRAM pojawiło się gwałtowne migotanie i szarpanie obrazu (skoki o 3-4 zegary koloru w tył i w przód co kilka klatek na granicach kolumn) oraz niestabilność wynikająca z mid-frame zapisu do rejestru sprzętowego `HSCROL`.
- **Przyczyna**: 
  1. Desynchronizacja fazowa (1-klatkowa rozbieżność): procedura `update_world_scrolling` w pętli głównej natychmiast nadpisywała zmienną `hscrol_fine = 3` dla bieżącej klatki, podczas gdy zamiana wskaźnika LMS w Display List (`dlist_game_action_lms + 2`) następowała dopiero w kolejnym przerwaniu VBLANK (`vblank_game`). W efekcie przez całą jedną klatkę ANTIC wyświetlał stary bufor VRAM z nową wartością `HSCROL = 3`, powodując gwałtowny skok obrazu o 6-8 pikseli w tył, a w kolejnej klatce (po zamianie LMS) skok do przodu.
  2. Zapis sprzętowego rejestru `HSCROL` ($D404) odbywał się w przerwaniach DLI w trakcie aktywnego rastra (`dli_game_action` na linii 32 oraz wielokrotne zerowanie w `dli_game_top` i `dli_game_bottom`), co powodowało niepotrzebne przełączanie stanu rejestru w trakcie generowania obrazu i mikro-drgania cykli.
- **Rozwiązanie ([scenes/game.asm](scenes/game.asm), [tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Wprowadzono zmienną buforującą `hscrol_next` w [scenes/game.asm](scenes/game.asm).
  - W procedurze `update_world_scrolling` obliczona wartość przewijania zapisywana jest do `hscrol_next` zamiast bezpośrednio do rejestru roboczego `hscrol_fine`.
  - W przerwaniu VBLANK `vblank_game` sprzężono atomowo: przepisanie `hscrol_fine = hscrol_next`, **bezpośredni zapis do rejestru sprzętowego `sta HSCROL` ($D404)** oraz przełączenie wskaźnika LMS Display List (`dlist_game_action_lms + 2`). Wartości sprzętowe wpisywane są w wygaszaniu pionowym, gdy ANTIC nie pobiera linii obrazu.
  - Usunięto zbędne i szkodliwe zapisy `sta HSCROL` z przerwań linii `dli_game_top`, `dli_game_action` oraz `dli_game_bottom` (linie pasków statusu nie mają ustawionego bitu `DL_HSCROL`, więc ANTIC ich nie przesuwa niezależnie od wartości w rejestrze).
  - Zaktualizowano procedury `game_init` oraz `init_level_screens`, inicjalizując `hscrol_next = 3` i `HSCROL = 3`.
  - W [tests/test_scrolling.py](tests/test_scrolling.py) dodano test jednostkowy `test_vblank_game_commits_hscrol_and_lms_swap` oraz zaktualizowano asercje na `HSCROL_NEXT`.
  - Wszystkie 125 testów py65 zakończone sukcesem (`125 passed`), walidacja mapy pamięci w `make all` potwierdzona.


## [2026-09-16] - Eliminacja rwania obrazu (Screen Tearing) poprzez sprzętowe podwójne buforowanie VRAM (Double Buffering)
- **Problem**: Podczas przewijania poziomu na ekranie widoczne było szarpanie i poziome rozrywanie obrazu (screen tearing) występujące regularnie co ~5 klatek przy przesunięciu o kolejną kolumnę.
- **Przyczyna**: Pętla `shift_vram_left` w [scenes/game.asm](scenes/game.asm) (~5000 cykli CPU, ~70 linii rastra) modyfikowała bezpośrednio bufor `GAME_ACTION_VRAM` w trakcie aktywnej generacji obrazu ANTIC, powodując wyświetlanie połówkowo przesuniętych danych przez wiązkę elektronów.
- **Rozwiązanie ([main.asm](main.asm), [scenes/game.asm](scenes/game.asm), [engine/flame_collision.asm](engine/flame_collision.asm), [tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Zaalokowano drugi bufor pola gry `GAME_ACTION_VRAM_B = $6400` ($6400–$660F, 528 B) w obszarze dawnego bufora `BLOCKING_VRAM`.
  - Wprowadzono zmienne kontrolne `active_vram_buf` (0/1), `vram_swap_pending` oraz tablicę starszych bajtów buforów `vram_hi_tbl` ($60, $64).
  - Nadano etykietę `dlist_game_action_lms` dla instrukcji LMS pola akcji w Display List [main.asm](main.asm).
  - Przebudowano procedurę `shift_vram_left` na dwa dedykowane, zoptymalizowane warianty: `shift_vram_a_to_b` oraz `shift_vram_b_to_a` (odliczanie w dół `DEX/BPL`), czytające z bufora wyświetlanego (`VRAM_FRONT`) i zapisujące do bufora tylnego (`VRAM_BACK`), eliminując zakłócenia aktywnego rastra.
  - Zaktualizowano procedurę strumieniowania `@stream_screen_col` oraz czyszczenia ogona `level_tail_cols` w [scenes/game.asm](scenes/game.asm), aby kierowały zapis kolumny 47 do bufora tylnego oraz ustawiały flagę `vram_swap_pending = 1`.
  - W przerwaniu VBLANK `vblank_game` w [scenes/game.asm](scenes/game.asm) dodano atomowe przełączanie wskaźnika LMS w Display List (`sta dlist_game_action_lms + 2`) oraz negację flagi `active_vram_buf` (zajmujące ~20 cykli CPU).
  - W procedurze `erase_cur_object` w [engine/flame_collision.asm](engine/flame_collision.asm) zapewniono jednoczesne wymazywanie niszczonych przeszkód i zbieranych sekretów z obu buforów VRAM (`$6000` i `$6400`), zapobiegając desynchronizacji obiektów między buforami.
  - W procedurze `init_level_screens` w [scenes/game.asm](scenes/game.asm) dodano czyszczenie i synchronizację obu buforów A i B przy starcie poziomu.
  - Przeniesiono moduł `scenes/gameover.asm` do segmentu `LOW_CODE_ADDR` ($080B–$1FA9), zwalniając 530 bajtów w segmencie `CODE_ADDR` ($2800–$3E32) i zapewniając 461 bajtów wolnego marginesu przed adresem `$4000`.
  - Zaktualizowano testy [tests/test_scrolling.py](tests/test_scrolling.py), weryfikując poprawne działanie obu kierunków przesunięcia oraz strumieniowania do bufora docelowego.
  - Wszystkie 124 testy py65 zaliczone (`124 passed in 18.40s`), pełna weryfikacja mapy pamięci w `make all`.

## [2026-09-16] - Naprawa odnawiania się zebranych obiektów secret po śmierci smoka (Respawn Persistence)
- **Problem**: Gdy smok zebrał obiekty typu `secret`, a następnie zginął i poziom rozpoczynał się od nowa, zebrane wcześniej sekrety pojawiały się ponownie na planszy (umożliwiając wielokrotne zbieranie tych samych bonusów).
- **Przyczyna**: Procedura `respawn_dragon` w [scenes/game.asm](scenes/game.asm) wywoływała procedurę `init_flame_collision`, która zerowała całą 256-bajtową tablicę bitmasek `screen_obj_destroyed`. Gdy po zresetowaniu parametrów smoka wywoływana była procedura `init_level_screens` -> `bake_screen`, z powodu wyczyszczonej maski `screen_obj_destroyed` silnik traktował wszystkie obiekty jako niezebrane/żywe i wypiekał je na nowo do bufora VRAM i kolizji.
- **Rozwiązanie ([scenes/game.asm](scenes/game.asm), [tests/test_secret_collision.py](tests/test_secret_collision.py))**:
  - Usunięto zbędne wywołanie `jsr init_flame_collision` z procedury `respawn_dragon` w [scenes/game.asm](scenes/game.asm). `screen_obj_destroyed` jest teraz zerowany wyłącznie przy inicjalizacji nowej gry w `game_init`, natomiast pozostaje zachowany w trakcie trwania całej rozgrywki (run persistence).
  - Zaktualizowano testy integracyjne py65 w [tests/test_secret_collision.py](tests/test_secret_collision.py) (`test_secret_run_persistence_and_game_init_restoration` oraz `test_level1_screen_secret_persistence_and_game_init_restoration`), aby symulowały rzeczywistą procedurę `RESPAWN_DRAGON` i weryfikowały, że zebrane sekrety nie są re-renderowane do buforów stagingowych ani aktywnego pola gry `GAME_ACTION_VRAM`.
  - Wszystkie 124 testy py65 przeszły pomyślnie (`124 passed in 9.83s`), weryfikacja mapy pamięci `make all` zakończona sukcesem.


## [2026-09-15] - Naprawa uszkodzonego obrazu tytułowego po rozgrywce (Relokacja STUB_VRAM)
- **Problem**: Po zakończeniu rozgrywki (Game Over -> Title Screen) górna część obrazu tytułowego (~1/4 ekranu) była uszkodzona (nadpisana zerami/znakami).
- **Przyczyna**: Bufor tekstu `STUB_VRAM = $4000` nakładał się bezpośrednio na pamięć bitmapy ekranu tytułowego (`VRAM_ADDR = $4000`, `$4000-$5B67`). Procedury `clear_stub_vram` oraz `print_at` wywoływane przez ekrany Intro, Level Name oraz Game Over trwale nadpisywały pierwsze 960 bajtów (24 linie Mode F) obrazka tytułowego.
- **Rozwiązanie ([main.asm](main.asm))**:
  - Przeniesiono `STUB_VRAM` z `$4000` na dedykowany adres **`$8800`** (`$8800-$8BBF`, 960 B), w obszarze wolnej pamięci RAM powyżej buforów stagingowych świata.
  - Zaalokowano bufor `stub_vram_buf :960 dta 0` pod adresem `org STUB_VRAM`.
  - Bitmapa ekranu tytułowego pod adresem `$4000` jest teraz całkowicie odizolowana i pozostaje nienaruszona przez cały czas trwania gry.
  - Wszystkie 124 testy py65 przeszły pomyślnie (`124 passed in 9.79s`), pomyślna walidacja mapy pamięci w `make check_memory`.

## [2026-09-15] - Dynamiczne pieczenie ekranów z list obiektów (Uwolnienie >20 KB RAM)
- **Architektura Ping-Pong Staging Buffers i kompresja danych świata ([scripts/labirynt_builder.py](scripts/labirynt_builder.py), [main.asm](main.asm), [scenes/game.asm](scenes/game.asm), [engine/flame_collision.asm](engine/flame_collision.asm))**:
  - Wyeliminowano przechowywanie statycznych 440-bajtowych matryc VRAM oraz siatek kolizji dla każdego ekranu w pamięci RAM (co dla 20 ekranów pochłaniało ~18 KB, uniemożliwiając rozbudowę gry do 10 ekranów na poziom).
  - Wprowadzono kompaktową reprezentację ekranów jako list instancji obiektów: `screen_XXX_codes` (1 bajt na obiekt), `screen_XXX_coords` (1 spakowany bajt X/Y na obiekt) oraz `screen_XXX_obj_count`. Rozmiar danych 20 ekranów w pliku wynikowym spadł z 31,5 KB do ~1,5 KB danych maszynowych.
  - Zaalokowano podwójny bufor roboczy (`screen_buf_a_vram/blk`, `screen_buf_b_vram/blk`, łącznie 1760 bajtów) tuż za danymi świata w [main.asm](main.asm).
  - Zaimplementowano ultraszybką procedurę `bake_screen` w [scenes/game.asm](scenes/game.asm), która w czasie rzeczywistym renderuje kafelki obiektów oraz maski kolizji (blocking, interactive, secret) do wyznaczonego bufora stagingowego, z automatycznym pomijaniem obiektów zniszczonych na podstawie 256-bajtowej bitmaski `screen_obj_destroyed`.
  - Wprowadzono wskaźniki buforów ping-pong: `cur_left_vram_ptr`/`cur_left_blk_ptr` (lewy, schodzący ekran) oraz `incoming_screen_vram_ptr`/`incoming_screen_blk_ptr` (prawy, wjeżdżający ekran).
  - W procedurze `scroll_playfield_step` przy `incoming_col_idx == 40` wskaźniki buforów zamieniają się miejscami (swap), a kolejny ekran labiryntu jest natychmiast pieczony do zwolnionego bufora (~0.3 klatki, wykonywane raz na kilkaset klatek).
  - Zaktualizowano procedury kolizji [engine/flame_collision.asm](engine/flame_collision.asm) (`init_blocking_cols`, `shift_blocking_cols`, `erase_object_from_source_buffers`) do pracy na dynamicznych buforach stagingowych. Usunięto zbędne tablice backupowe sekretów, upraszczając `restore_all_secrets` do `rts`.
  - Przeniesiono moduły `scenes/text_utils.asm` oraz `scenes/intro.asm` do `LOW_CODE_ADDR` ($080B-$1D81), zabezpieczając segment `CODE_ADDR` przed kolizją z adresem `$4000`.
  - **Efekt**: Uwolniono ponad **20 KB** pamięci RAM (w tym 15,265 bajtów ciągłej wolnej przestrzeni `$845F-$BFFF`), co pozwala bez przeszkód rozbudować grę do 10+ ekranów na każdy labirynt.
- **Weryfikacja i testy ([tests/test_labirynt_builder.py](tests/test_labirynt_builder.py), [tests/test_scrolling.py](tests/test_scrolling.py), [tests/test_secret_collision.py](tests/test_secret_collision.py))**:
  - Zaktualizowano asercje testów emulatora `py65` do weryfikacji buforów stagingowych i list obiektów.
  - Wszystkie 124 testy jednostkowe przeszły pomyślnie (`124 passed in 10.22s`), pełna weryfikacja mapy pamięci zakończona sukcesem.

## [2026-09-15] - Relokacja pamięci dla 20 ekranów i rozszerzonego świata poniżej $BFFF
- **Relokacja DLIST, GAME_FONT oraz WORLD_DATA ([main.asm](main.asm), [Makefile](Makefile), [scripts/gen_animated_charset.py](scripts/gen_animated_charset.py), [engine/charset_anim.asm](engine/charset_anim.asm))**:
  - Rozwiązano błąd przekroczenia granicy pamięci RAM (`$BFFF`) po dodaniu kolejnych ekranów `CITY_03` i `CITY_04` (łącznie 20 ekranów i 3 labirynty, zajmujących wcześniej przestrzeń aż do `$C4B5`).
  - Przeniesiono `DLIST_ADDR` na adres **`$6610`** (316 B w luce po buforze siatki kolizji `BLOCKING_VRAM` `$6400-$660F`, mieszcząc się w całości w 1 KB bloku `$6400-$67FF`).
  - Przeniesiono czcionkę gry `GAME_FONT_ADDR` z `$6C00` na **`$6800`** (`$6800-$6BFF`, wyrównana do 1 KB dla `CHBASE`). Zaktualizowano parametr `--charset-base 0x6800` w `Makefile` i generatorze.
  - Przesunięto początek danych świata `WORLD_DATA_ADDR` z `$7000` na **`$6C00`**, zyskując 1024 bajty ciągłej przestrzeni RAM.
- **Przeniesienie tablic wymiarów obiektów do nieużywanego obszaru PMG ([scripts/labirynt_builder.py](scripts/labirynt_builder.py))**:
  - Przeniesiono generowanie 256-bajtowych tablic `obj_type_width` i `obj_type_height` (Structure-of-Arrays) z segmentu danych świata (`gen/world_data.asm`) do pliku `gen/world_obj_tiles.asm` dołączanego na końcu bloku `ENGINE`.
  - Tablice te ulokowano w bezpiecznym, nieużywanym przez DMA ANTIC obszarze bufora PMG single-line (`$20AE-$22AD`), z zachowaniem 82-bajtowego bufora bezpieczeństwa przed buforem pocisków ognia smoka (`$2300-$23FF`). Zysk w strefie world data: 512 bajtów.
  - W sumie odzyskano 1536 bajtów przestrzeni. Dane świata kończą się na `$BEDA`, z 293 bajtami bezpiecznego headroomu do limitu OS ROM `$BFFF`.
- **Weryfikacja testów ([tests/test_flame_collision.py](tests/test_flame_collision.py), [tests/test_status_bar.py](tests/test_status_bar.py), [tests/test_secret_collision.py](tests/test_secret_collision.py))**:
  - Zaktualizowano testy emulacji py65 do dynamicznego ustalania indeksu labiryntu zawierającego ekran `TOLEM_01`, dzięki czemu testy poprawnie przechodzą niezależnie od kolejności labiryntów ustalonej w `world/project.yaml`.
  - Wszystkie 124 testy jednostkowe przeszły pomyślnie (`124 passed in 18.12s`).

## [2026-09-15] - Zmiana kolejności labiryntów (Góra/Dół) w Labirynt Studio
- **UI Labirynt Studio ([labirynt_studio/ui/labyrinths_widget.py](labirynt_studio/ui/labyrinths_widget.py))**:
  - Dodano przyciski przesuwania labiryntów w górę (`▲`, `btn_lab_up`) oraz w dół (`▼`, `btn_lab_down`) obok przycisku "Usuń" w panelu zarządzania labiryntami.
  - Zaimplementowano metody `_move_labyrinth_up()` oraz `_move_labyrinth_down()`, które zamieniają sąsiednie elementy na liście `project.labyrinths`, odświeżają widok z zachowaniem zaznaczenia aktywnego labiryntu i emitują sygnał `labyrinths_changed` (oznaczający projekt jako zmodyfikowany `dirty`).
- **Respektowanie kolejności przez grę**:
  - Kompilator świata [scripts/labirynt_builder.py](scripts/labirynt_builder.py) generuje tablice labiryntów (`labyrinths_screen_count`, `labyrinths_screens_lo`/`hi`, `labyrinths_name_lo`/`hi`) dokładnie w kolejności listy `project.labyrinths` zdefiniowanej w `world/project.yaml`.
  - Silnik gry [scenes/game.asm](scenes/game.asm) rozpoczyna rozgrywkę od indeksu `current_level_idx = 0` (pierwszy labirynt na liście) i przy przejściu na kolejny poziom wykonuje `inc current_level_idx`, w pełni respektując kolejność ustaloną w edytorze.
- **Testy jednostkowe ([tests/test_labyrinths_widget.py](tests/test_labyrinths_widget.py))**:
  - Dodano test `test_labyrinths_widget_move_up_down` weryfikujący przestawianie pozycji labiryntów góra/dół, zachowanie na skrajnych pozycjach oraz emisję zdarzeń `labyrinths_changed`.
  - Wszystkie 124 testy jednostkowe przeszły pomyślnie (`124 passed`).


## [2026-09-15] - Relokacja segmentów pamięci RAM dla obsługi 3 poziomów poniżej $C000
- **Optymalizacja mapy pamięci RAM ([main.asm](main.asm), [Makefile](Makefile), [scripts/gen_animated_charset.py](scripts/gen_animated_charset.py))**:
  - Rozwiązano błąd przekroczenia granicy pamięci użytkownika (`Memory boundary violation: Segment 'FONT' ends at $C2D6, exceeding user RAM limit of $BFFF`) po dodaniu trzeciego poziomu (`LEVEL_01: Chmurny Gród`, ekrany `CITY_01`, `CITY_02`).
  - Przeniesiono segment czcionki tekstowej `FONT_ADDR` z `$7000` na **`$5C00`** (`$5C00-$5FFF`, 1024 bajty, wyrównana do 1 KB dla `CHBASE`).
  - Przeniesiono segment czcionki gry `GAME_FONT_ADDR` z `$7400` na **`$6C00`** (`$6C00-$6FFF`, 1024 bajty, wyrównana do 1 KB dla `CHBASE`), optymalnie wypełniając nieużywaną lukę za listami ekranowymi `DLIST_ADDR` ($6800-$693B).
  - Skonfigurowano `STUB_VRAM = $4000` (bufor tekstu 960 B dla ekranów statycznych Intro, Level Name i Game Over), wykorzystujący przestrzeń bufora obrazu tytułowego po zakończeniu sceny tytułowej.
  - Zwolniono 2048 bajtów ciągłej przestrzeni i przesunięto początek danych świata **`WORLD_DATA_ADDR` z `$7800` na `$7000`**.
  - Zaktualizowano parametr generatora `--charset-base 0x6C00` w `Makefile` oraz `scripts/gen_animated_charset.py`.
  - Dane świata 18 ekranów i 3 poziomów kończą się teraz bezpiecznie na `$BAD6`, pozostawiając **1321 bajtów wolnego zapasu** do granicy OS ROM (`$C000`).
- **Testy jednostkowe ([tests/test_charset_anim.py](tests/test_charset_anim.py))**:
  - Zaktualizowano testy animacji czcionek do dynamicznego pobierania adresu bazowego `labels['GAME_FONT_ADDR']` zamiast sztywnego `$7400`.
  - Wszystkie 123 testy jednostkowe przeszły pomyślnie (`123 passed`).


## [2026-09-15] - Priorytet sprajta smoka na pierwszym planie (GTIA PRIOR)
- **Konfiguracja priorytetów GTIA ([scenes/game.asm](scenes/game.asm), [engine/level_name.asm](engine/level_name.asm))**:
  - Poprawiono wartość rejestru `GPRIOR`/`PRIOR` z błędnej wartości `$09` (%00001001) na `$11` (%00010001).
  - Wartość `$09` miała ustawiony bit 3 (`$08`), który w układzie GTIA przypisuje priorytet playfieldu nad sprajtami (`PF0 > PF1 > P0..P3 > PF2 > PF3 > BAK`). W efekcie kafelki tła rysowane kolorami `COLPF0` i `COLPF1` (np. drzewa, ściany, przeszkody) przykrywały sprajt smoka (`P0`).
  - Ustawienie bitu 0 (`$01`) bez bitu 3 wymusza ścisły priorytet 1 (`P0 > P1 > P2 > P3 > PF0 > PF1 > PF2 > PF3 > BAK`), gwarantując, że sprajt smoka Jabberwocky (`Player 0`) jest zawsze rysowany na pierwszym planie i przykrywa wszystkie kolory playfield'u (`PF0..PF3`) oraz tło (`BAK`).
  - Ustawienie bitu 4 (`$10`) poprawnie włącza tryb 5. gracza (Multiple Player Enable) dla 4 pocisków PMG reprezentujących jęzor ognia smoka, pobierających barwę z rejestru `COLPF3` (`pal_action_breath`).
  - W przerwaniu `dli_game_action` dodano bezpośredni zapis `lda #$11; sta PRIOR` zabezpieczający priorytet pierwszoplanowy smoka w obszarze gry.
  - W przerwaniu `dli_game_bottom` dodano przełączenie `lda #$09; sta PRIOR` wyłącznie na czas dolnego paska stanu, zapewniając widoczność tekstu trybu 2 (`PF1`) nad podkładowymi 4-krotnymi blokami sprajtów `P0..P3`.
- **Testy jednostkowe ([tests/test_dragon_priority.py](tests/test_dragon_priority.py), [tests/test_level_name.py](tests/test_level_name.py))**:
  - Utworzono zestaw testów `test_dragon_priority.py` weryfikujący:
    - Ustawienie `GPRIOR` i `PRIOR` na `$11` (bit 0 = 1, bit 4 = 1, bit 3 = 0) w procedurze `game_init`.
    - Ustawienie `PRIOR = $11` w przerwaniu DLI obszaru akcji (`dli_game_action`).
    - Przełączenie `PRIOR = $09` w przerwaniu dolnego paska stanu (`dli_game_bottom`).
  - Zaktualizowano asercję w `test_level_name.py` do wartości `0x11`.

## [2026-09-15] - Automatyczne wyłączanie interpretera BASIC przez wektor INITAD
- **Główny moduł startowy ([main.asm](main.asm))**:
  - Zaimplementowano procedurę `disable_basic` (wykonywaną z zablokowanymi przerwaniami `sei`/`cli`), która ustawia bit 1 w rejestrze `PORTB` (`$D301`), bezpiecznie wyłączając 8 KB ROM interpretera BASIC i udostępniając ten obszar (`$A000-$BFFF`) jako pełnoprawny RAM pod dane świata gry.
  - Skonfigurowano wektor inicjalizacji DOS **`INITAD` (`$02E2`)** wskazujący na `disable_basic`, dzięki czemu wyłączenie BASIC następuje natychmiast podczas ładowania pliku XEX, zanim loader zacznie wczytywać segment danych świata (`$7800-$BADB`) do pamięci.
  - Dodano wywołanie `jsr disable_basic` w procedurze `start`, gwarantując wyłączenie BASIC-a również w przypadku bezpośredniego skoku pod wektor `RUNAD`.
- **Weryfikacja mapy pamięci ([scripts/generate_memory_map.py](scripts/generate_memory_map.py), [tests/test_generate_memory_map.py](tests/test_generate_memory_map.py))**:
  - Zweryfikowano poprawną identyfikację wektora `INITAD` ($02E2-$02E3) jako typu `vector` oraz brak naruszenia ciągłości segmentu `LOW_CODE_ADDR` ($0800-$20AD).
  - Rozszerzono `test_parse_real_jabberwocky_lab_and_lst` o weryfikację obecności wektora `INITAD` w generowanej mapie pamięci.
- **Testy jednostkowe ([tests/test_disable_basic.py](tests/test_disable_basic.py))**:
  - Dodano `test_disable_basic_sets_portb_bit1` symulujący stan początkowy z włączonym BASIC-em i weryfikujący ustawienie bitu 1 w `PORTB` przy zachowaniu bitu 0 (aktywny OS ROM).
  - Dodano `test_xex_contains_initad_vector` sprawdzający obecność bloku `INITAD` w wynikowym pliku binarnym `jabberwocky.xex` oraz zgodność adresu docelowego z symbolem `DISABLE_BASIC`.

## [2026-09-15] - Nieśmiertelność smoka podczas ziania ogniem (Fire Invincibility)
- **Silnik kolizji ([engine/flame_collision.asm](engine/flame_collision.asm))**:
  - Dodano warunek w procedurze `check_dragon_blocking_collision`: gdy smok zieje ogniem (`fire_state != 0`), procedura natychmiast wychodzi z wyczyszczoną flagą Carry (`clc; rts`), ignorując kolizje śmiertelne z obiektami blokującymi (`blocking == true`).
  - Procedura `check_dragon_secret_collision` nie sprawdza `fire_state`, dzięki czemu smok podczas ziania ogniem wciąż w pełni zbiera obiekty typu Secret i Interactive oraz otrzymuje punkty i bonusy.
- **Testy jednostkowe ([tests/test_secret_collision.py](tests/test_secret_collision.py))**:
  - Dodano test `test_fire_breathing_invincibility_against_blocking_objects` sprawdzający, że przy `fire_state == 0` kolizja ze ścianą jest wykrywana, natomiast przy `fire_state != 0` (faza 1 oraz 2) kolizja jest ignorowana i smok nie ginie (`dragon_dying == 0`).
  - Dodano test `test_fire_breathing_still_collects_secrets` potwierdzający zbieranie i wymazywanie sekretów podczas aktywnego ziania ogniem.
- **Obsługa buforów PMG ([scenes/game.asm](scenes/game.asm))**:
  - Zidentyfikowano przyczynę pozostawania nieruchomego duszka smoka po przejściu na kolejny poziom: w `advance_to_next_level` rejestr `dragon_prev_y` był natychmiast nadpisywany wartością `DRAGON_START_Y` (114), bez wymazania poprzedniej pozycji smoka (np. Y=40 u góry ekranu). W rezultacie procedura `render_dragon` po zakończeniu ekranu tytułowego poziomu czyściła wyłącznie linie wokół 114, pozostawiając stary kształt duszka na skanliniach 40..66 w pamięci Player 0 RAM (`P0_ADDR`).
  - Utworzono procedurę `clear_action_pmg`, która czyści do zera wszystkie bufory PMG graczy i pocisków ($2300–$27FF), a następnie odtwarza dolne 8 linii maski statusu ($FF) na pozycji `bot_bar_pmg_y`.
  - Wpięto `clear_action_pmg` do procedury `advance_to_next_level`, `respawn_dragon` oraz `game_init`.
- **Testy jednostkowe ([tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Rozszerzono `test_advance_to_next_level_refills_energy_to_100_percent` o weryfikację całkowitego wyczyszczenia pamięci `P0_ADDR` na poprzedniej pozycji smoka ($Y=80$).
  - Dodano test `test_clear_action_pmg_clears_ghost_dragon_across_whole_buffer` sprawdzający kompletne zerowanie całego bufora `P0..P3` i `M` oraz nienaruszenie nakładki paska stanu.
- **Silnik kolizji ([engine/flame_collision.asm](engine/flame_collision.asm))**:
  - Zidentyfikowano przyczynę ignorowania sekretów w kolejnych rozgrywkach: tablica `screen_destroyed_offsets` posiadała jedynie 8 wpisów dla 8 ekranów, podczas gdy świat gry posiada 16 ekranów, a Poziom 1 (`LEVEL_01`) wykorzystuje ekrany o indeksach 9–15 (`TOLEM_01`..`TOLEM_07`).
  - Dla ekranów $\ge 8$ odczyt przesunięcia z `screen_destroyed_offsets` wychodził poza tablicę, powodując nakładanie się masek obiektów oraz wyliczanie przesunięć 64 i 128 w buforze `screen_obj_destroyed`.
  - Bufor `screen_obj_destroyed` miał rozmiar zaledwie 40 bajtów, a procedura `init_flame_collision` czyściła tylko 40 bajtów (`ldx #39`). W efekcie bajty powyżej 40 nigdy nie były zerowane i w kolejnych grach obiekty na tych ekranach były błędnie uznawane za zniszczone/zebrane (`bne @next_obj`), przez co smok przelatywał przez widoczne sekrety bez ich zbierania.
  - Rozszerzono `screen_destroyed_offsets` do 32 ekranów (po 8 bajtów na ekran = do 64 obiektów/ekran bez kolizji).
  - Rozszerzono `screen_obj_destroyed` do pełnych 256 bajtów (`:256 dta 0`).
  - Zaktualizowano `init_flame_collision`, aby czyściła całe 256 bajtów (`ldx #0; sta screen_obj_destroyed,x; inx; bne @clr_loop`), zapewniając czysty stan wszystkich masek przy starcie gry (`game_init`) oraz po respawnie smoka (`respawn_dragon`).
- **Testy jednostkowe ([tests/test_secret_collision.py](tests/test_secret_collision.py))**:
  - Dodano test `test_init_flame_collision_clears_all_256_bytes` weryfikujący zerowanie całego 256-bajtowego bufora po wypełnieniu brudnymi danymi `$FF`.
  - Dodano test `test_level1_screen_secret_persistence_and_game_init_restoration` weryfikujący zbieranie sekretów na ekranie Poziomu 1 (`TOLEM_01`, ekran 9), ich trwałość w trakcie rozgrywki oraz poprawne odnawianie w buforach i czyszczenie bitmaski po rozpoczęciu nowej gry (`game_init`).
- **Kompilator świata ([scripts/labirynt_builder.py](scripts/labirynt_builder.py), [Makefile](Makefile))**:
  - Rozszerzono `obj_type_flags` o bit 7 (`$80`: `has_empty_tiles`), oznaczający obiekty zawierające co najmniej jeden pusty/przezroczysty kafelek (`tile == 0`).
  - Dodano generator `generate_obj_tiles_asm`, tworzący plik `gen/world_obj_tiles.asm` z tablicami kafli (`obj_code_<XX>_tiles`) oraz wskaźnikami Structure-of-Arrays (`obj_type_tiles_lo`, `obj_type_tiles_hi`).
  - Umieszczono tablice kafli w segmencie `LOW_CODE_ADDR` ($0800–$27FF, >2KB wolnego miejsca), chroniąc przestrzeń High RAM i granicę OS ROM ($C000+).
- **Wskaźnik w Zero Page ([zeropage.asm](zeropage.asm))**:
  - Zaalokowano 16-bitowy wskaźnik `PTR_COLL = $88` na potrzeby bezpośredniego adresowania matrycy kafli obiektu kanddata.
- **Silnik kolizji ([engine/flame_collision.asm](engine/flame_collision.asm))**:
  - Zaimplementowano procedurę `fc_calc_tile_offset` (`Y = dy * width + dx`) dla dynamicznego indeksowania kafli wewnątrz obiektu.
  - Zoptymalizowano `check_single_screen_secret` oraz `check_single_screen_flame`: dla obiektów 100% litych (`bit 7 == 0`) kolizja po bounding boxie jest potwierdzana natychmiast (`bpl` -> 2 cykle). Dla obiektów o nieregularnym kształcie (`bit 7 == 1`, np. piramidy, palmy, beczki z pustymi rogami) sprawdzane są przecięcia ze smokiem/płomieniem – jeśli kafel na pozycji kolizji to 0, kandydat jest ignorowany i sprawdzane są kolejne obiekty na ekranie.
  - Zaktualizowano procedury `erase_cur_object` oraz `erase_object_from_source_buffers`: dla obiektów z pustymi kaflami wymazywane są wyłącznie komórki z niezerowym kaflem, zapobiegając nadpisywaniu tła lub sąsiadujących obiektów w buforach VRAM i `blocking_col8/9`.
- **Testy jednostkowe ([tests/test_secret_collision.py](tests/test_secret_collision.py), [tests/test_flame_collision.py](tests/test_flame_collision.py))**:
  - Dodano test `test_obj_type_flags_has_empty_bit` weryfikujący flagę bitu 7 dla obiektów z pustymi kaflami i w 100% litych.
  - Dodano test `test_secret_empty_glyph_ignored_by_collision` weryfikujący ignorowanie kolizji smoka z pustym narożnikiem `BARREL_2_2` oraz jej wykrywanie na kafelku litym.
  - Dodano test `test_flame_empty_glyph_ignored_by_collision` weryfikujący brak zniszczenia `PALM_SWAMP` przy trafieniu w pusty kafelek narożnika i poprawne niszczenie przy sięgnięciu kafelka litego.

## [2026-09-14] - Aktualizacja reguł bonusów dla obiektów Secret i Interactive
- **Mechanika nagród ([engine/flame_collision.asm](engine/flame_collision.asm))**:
  - Zaktualizowano procedurę `check_single_screen_secret` i logikę przyznawania bonusów:
    - **Tylko Secret (`$04`)**: SCORE + 1 oraz **ENERGIA + 10** sub-kroków (wywołanie `increase_energy_10`).
    - **Tylko Interactive (`$02`)**: SCORE + 5, **ENERGIA + 40** sub-kroków (`increase_energy_40`) oraz **LIVES + 1** (nowa procedura `add_life_1` z limitem 99 i odświeżeniem paska stanu).
    - **Secret + Interactive (`$06`)**: SCORE + 10, **ENERGIA + 80** sub-kroków (`increase_energy_80`) oraz **SHOTS + 1** (`add_shot_1`).
  - Zaimplementowano procedurę `increase_energy_n` z punktami wejścia `increase_energy_10`, `increase_energy_40`, `increase_energy_80`, `increase_energy_100`.
- **Testy jednostkowe ([tests/test_secret_collision.py](tests/test_secret_collision.py), [tests/test_charset_anim.py](tests/test_charset_anim.py))**:
  - Zaktualizowano asercje przyrostu energii (+10, +40, +80) oraz dodatkowego życia (+1) przy zbieraniu obiektów.
  - Dopasowano `test_update_animated_charset_segment_transition` do zaktualizowanych wartości powtórzeń segmentów w [chars/animated.json](chars/animated.json).

## [2026-09-14] - Dynamiczny pionowy bounding box smoka zależny od klatki animacji
- **Kompilator duszków ([scripts/compile_sprites.py](scripts/compile_sprites.py))**:
  - Dodano automatyczne obliczanie pionowego zakresu niezerowych pikseli (`min_y` oraz `max_y`) dla każdej klatki animacji duszka.
  - Generowanie tablic `dragon_frame_min_y` i `dragon_frame_max_y` w formacie Structure-of-Arrays w generowanym pliku `gen/dragon_sprite.asm`.
- **Weryfikacja kolizji ([engine/flame_collision.asm](engine/flame_collision.asm))**:
  - W procedurach `check_dragon_blocking_collision` oraz `check_dragon_secret_collision` zastąpiono stałą wysokość 26 linii dynamicznym obliczaniem zakresu wierszy Mode 5 (`dc_dragon_row_min` i `dc_dragon_row_max_p1`) z użyciem rejestru `ANIM_PHASE+1` oraz tablic `dragon_frame_min_y` i `dragon_frame_max_y`.
  - Zapobiega to fałszywym kolizjom ze ścianami/przeszkodami w klatkach ze złożonymi skrzydłami (np. klatka 3 o wysokości 11 linii zamiast 26).
- **Testy jednostkowe ([tests/test_secret_collision.py](tests/test_secret_collision.py), [tests/test_compile_sprites.py](tests/test_compile_sprites.py), [tests/test_flame_collision.py](tests/test_flame_collision.py), [tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Dodano test `test_dragon_frame_dependent_collision_bounds` weryfikujący brak kolizji w klatce 3 (złożone skrzydła) oraz kolizję w klatce 7 (rozpostarte skrzydła) przy identycznej pozycji pionowej.
  - Zaktualizowano indeks poziomu na 1 w testach sprawdzających ekrany lasu `FOREST_01`.

## [2026-09-14] - Poprawka izolacji QSettings i domyślnej palety PF0 w Object Studio
- **Object Studio ([object_studio/main.py](object_studio/main.py))**:
  - Zmieniono sygnaturę `load_resources` na `save_settings: bool = False`, aby wewnętrzne lub testowe wywołania ładowania zasobów nie nadpisywały automatycznie rejestru `QSettings` systemu operacyjnego.
  - Zapis do `QSettings` odbywa się wyłącznie przy celowej zmianie w oknie `action_configure_resources`.
- **Testy jednostkowe ([tests/test_object_studio_resources.py](tests/test_object_studio_resources.py))**:
  - Wprowadzono autouse fixture `isolate_settings_and_colors` izolującą `QSettings` w pamięci oraz przywracającą oryginalną paletę `DEFAULT_COLORS` po zakończeniu testów, zapobiegając wyciekaniu tymczasowych danych testowych do środowiska deweloperskiego użytkownika.
  - Zresetowano klucz `colors_path` w `QSettings` na `world/colors.yaml` (`PF0 = (140, 70, 0)` / `#8c4600`).

## [2026-09-14] - Podgląd graficzny obiektów (ikony) na liście w Object Studio
- **Lista obiektów ([object_studio/widgets/object_list_widget.py](object_studio/widgets/object_list_widget.py))**:
  - Dodano renderowanie małych ikon dla każdego obiektu na liście (`QListWidget.setIconSize(QSize(32, 32))`).
  - Zaimplementowano metodę `_render_icon` renderującą piksele kafli obiektu na podstawie aktualnego charsetu (`Charset`) i palety barw Atari, ze skalowaniem nearest-neighbor (zachowanie ostrości pikseli Atari).
  - Dodano metody `set_charset`, `set_colors` oraz `update_object_item`, dzięki czemu ikony na liście odświeżają się dynamicznie przy edycji na płótnie, zmianie właściwości oraz zmianie zasobów.
- **Główne okno ([object_studio/main.py](object_studio/main.py))**:
  - Przekazano `charset` i kolory do `ObjectListWidget` przy wczytywaniu zasobów i zmianie parametrów.
  - Podłączono `update_object_item` pod zdarzenia `_on_canvas_changed` oraz `_on_prop_changed` (natychmiastowa aktualizacja ikony obiektu na liście podczas rysowania).
- **Testy jednostkowe ([tests/test_object_studio_list.py](tests/test_object_studio_list.py))**:
  - Dodano test `test_object_list_widget_icon_rendering` weryfikujący generowanie i aktualizację ikon obiektów.

## [2026-09-14] - Konfiguracja i automatyczne ładowanie zasobów w Object Studio
- **Object Studio ([object_studio/main.py](object_studio/main.py))**:
  - Dodano obsługę argumentów wiersza poleceń (`--objects`, `--colors`, `--charset`) ze standardowymi wartościami domyślnymi (`world/objects.yaml`, `world/colors.yaml`, `fonts/game.fnt`).
  - Dodano automatyczne wczytywanie wszystkich trzech zasobów przy starcie programu (koniec z koniecznością ręcznego otwierania każdego pliku z osobna).
  - Wprowadzono zapamiętywanie skonfigurowanych ścieżek w rejestrze ustawień `QSettings("Atari", "ObjectStudio")`.
  - W menu `File` dodano opcję `Konfiguruj zasoby...` otwierającą dedykowane okno dialogowe wyboru plików.
  - Zaimplementowano metodę `load_resources` przeładowującą definicje obiektów, paletę kolorów Atari oraz zestaw znaków (.fnt) w czasie działania aplikacji z automatycznym odświeżeniem płótna, palety i listy.
  - W przypadku braku plików zasobów przy starcie program wyświetla okno dialogowe z prośbą o wskazanie poprawnych ścieżek (analogicznie do Labirynt Studio).
- **Okno dialogowe zasobów ([object_studio/widgets/resource_dialog.py](object_studio/widgets/resource_dialog.py))**:
  - Utworzono komponent `ResourceDialog` z polami wprowadzania i przyciskami przeglądania plików dla `objects.yaml`, `colors.yaml` oraz `game.fnt` wraz z walidacją ich istnienia przed zatwierdzeniem.
- **Ustawienia domyślne ([object_studio/settings.py](object_studio/settings.py))**:
  - Zaktualizowano kolory rezerwowe `DEFAULT_COLORS` do wartości odpowiadających `world/colors.yaml`.
- **Testy jednostkowe ([tests/test_object_studio_resources.py](tests/test_object_studio_resources.py))**:
  - Dodano zestaw testów sprawdzających walidację w `ResourceDialog`, automatyczne ładowanie i przeładowywanie zasobów w `MainWindow` oraz parsowanie argumentów CLI.

## [2026-09-14] - Resetowanie energii smoka do 100% na każdym nowym poziomie
- **Scena gry ([scenes/game.asm](scenes/game.asm))**:
  - W gałęzi `@have_another_level` procedury `advance_to_next_level` dodano wywołania `init_energy_bar` oraz `calc_energy_frames`, dzięki czemu po ukończeniu etapu i przejściu do kolejnego labiryntu smok zawsze startuje ze 100% energii (`COUNTER_FULL = 40`, `COUNTER_EIGHT = 83`).
  - Zresetowano również stan dynamiczny smoka (`dragon_y = DRAGON_START_Y`, `dragon_vel_hi/lo = 0`, `dragon_sub_y = 0`, wygaszenie strzałów i prędkość przelotowa `SCROLL_BASE_SPEED`).
- **Testy automatyczne ([tests/test_scrolling.py](tests/test_scrolling.py))**:
  - Dodano test `test_advance_to_next_level_refills_energy_to_100_percent` weryfikujący uzupełnienie paska energii w `GAME_STATUS_VRAM` (39 znaków $52 + 1 znak $53), liczników energii oraz pozycji smoka po przejściu do kolejnego labiryntu.
  - Wszystkie 102 testy przechodzą pomyślnie.

## [2026-09-14] - Reorganizacja pamięci RAM (relokacja silników pomocniczych do Low RAM $0800)
- **Architektura pamięci ([main.asm](main.asm))**:
  - Zdefiniowano segment `LOW_CODE_ADDR = $0800` w wolnej przestrzeni RAM (`$0800`–`$1FFF`, przed buforem PMG `$2000`).
  - Przeniesiono silniki pomocnicze (`engine/charset_anim.asm`, `engine/sound.asm`, `engine/flame_collision.asm`, `engine/level_name.asm`, `gen/dragon_sprite.asm`) z High RAM (`$7800+`, za danymi świata) do `LOW_CODE_ADDR` (`$0800`–`$1812`, 4115 bajtów).
  - Rozszerzone dane świata gry dla 16 ekranów / 2 labiryntów (`gen/world_data.asm`) mieszczą się teraz całkowicie w przedziale `$7800`–`$B8FF`, pozostawiając 1792 bajty wolnego bufora przed granicą OS ROM (`$BFFF`).
  - Zachowano ściśle rosnący porządek dyrektyw `org` w MADS (`$0800` -> `$2800` -> `$4000` -> `$6800` -> `$7000` -> `$7400` -> `$7800` -> `$02E0`).
- **Testy automatyczne**:
  - Zaktualizowano [tests/test_labirynt_builder.py](tests/test_labirynt_builder.py), [tests/test_level_name.py](tests/test_level_name.py) oraz [tests/test_scrolling.py](tests/test_scrolling.py) do dynamicznego odczytu liczby labiryntów i długości nazw poziomów z `world/project.yaml`.
  - Wszystkie 101 testów automatycznych py65 / pytest przechodzi pomyślnie.

## [2026-09-14] - Zmiana doładowania energii dla obiektów Interactive na 100 jednostek
- **Silnik kolizji (`engine/flame_collision.asm`)**:
  - Zmieniono procedurę doładowania energii przy zebraniu obiektu `Interactive` na `increase_energy_100` (100 sub-kroków `increase_energy_bar`, tj. 12.5 znaku paska energii z ograniczeniem do maksimum).
  - Zachowano aliasy kompatybilności `increase_energy_25` oraz `increase_energy_5`.
- **Testy automatyczne (`tests/test_secret_collision.py`)**:
  - Zaktualizowano testy `test_increase_energy_100` oraz `test_interactive_collection_flow` pod kątem 100 kroków doładowania energii.

## [2026-09-14] - Zwiększenie doładowania energii dla obiektów Interactive z 5 do 25
- **Silnik kolizji (`engine/flame_collision.asm`)**:
  - Zmieniono liczbę kroków doładowania energii przy zebraniu obiektu `Interactive` z 5 na 25 (`increase_energy_25`).
  - Procedura `increase_energy_25` wykonuje 25 sub-kroków `increase_energy_bar` (płynny przyrost energii o ponad 3 pełne znaki paska z zachowaniem limitu maksimum).
  - Zachowano alias wstecznej kompatybilności `increase_energy_5 = increase_energy_25`.
- **Testy automatyczne (`tests/test_secret_collision.py`)**:
  - Zaktualizowano test jednostkowy `test_increase_energy_25` oraz test integracyjny `test_interactive_collection_flow` pod kątem 25 kroków doładowania energii.

## [2026-09-14] - Poprawka kolejności przywracania obiektów w game_init
- **Scena gry (`scenes/game.asm`)**:
  - Przesunięto wywołania `init_flame_collision` oraz `restore_all_secrets` przed `init_level_screens` w procedurze `game_init`.
  - Zapobiegło to ładowaniu wyczyszczonego bufora `screens_vram[0]` do `GAME_ACTION_VRAM` oraz `blocking_col8/9` przed przywróceniem obiektów, dzięki czemu obiekty z ekranu 0 (w tym `Secret` i `Secret+Interactive`) odnawiają się poprawnie przy starcie nowej gry.
- **Testy automatyczne (`tests/test_secret_collision.py`)**:
  - Rozszerzono test `test_secret_run_persistence_and_game_init_restoration` o wywołanie `GAME_INIT` i weryfikację odtworzenia kafelków w aktywnym buforze `GAME_ACTION_VRAM`.

## [2026-09-14] - Zbieranie obiektów Interactive oraz Secret + Interactive
- **Baza danych i prekompilacja (`scripts/labirynt_builder.py`)**:
  - Rozszerzono `bake_screen_blocking` o bit 1 (`$02`) dla obiektów z flagą `interactive: true`.
  - Włączono obiekty z flagami `interactive` oraz `secret` do generowania tablic backupowych `secret_objs_backup` z poprawnym kodowaniem masek `$01`, `$02` i `$04`.
- **Silnik kolizji i mechanika nagród (`engine/flame_collision.asm`)**:
  - W `check_dragon_secret_collision`: rozszerzono filtr wierszy na maskę `$06` (`blocking_col8/9`), wykrywającą kafelki `interactive` ($02) oraz `secret` ($04).
  - W `check_single_screen_secret`: dodano zapamiętywanie flag obiektu (`fc_cur_obj_flags`) i selekcję nagród:
    - Flaga `interactive` (tylko): `SCORE + 5` (procedura `add_score_5`), `ENERGY + 5` jednostek/sub-kroków (procedura `increase_energy_5`).
    - Flagi `secret` AND `interactive`: `SCORE + 10` (procedura `add_score_10`), `SHOTS + 1` dodatkowy strzał (procedura `add_shot_1`).
    - Flaga `secret` (tylko): `SCORE + 1` (`add_score_1`).
  - Dodano podprogramy `add_score_5`, `add_score_10` (arytmetyka BCD), `increase_energy_5` (5-krotne wywołanie `increase_energy_bar` z cappingiem) oraz `add_shot_1` (`inc SHOTS`, max 99, odświeżenie paska stanu).
  - Dodano aliasy kompatybilności `check_dragon_item_collision` oraz `restore_all_collectibles`.
- **Testy automatyczne (`tests/test_secret_collision.py`)**:
  - Dodano 7 nowych testów weryfikujących procedury `ADD_SCORE_5`, `ADD_SCORE_10`, `ADD_SHOT_1`, `INCREASE_ENERGY_5`, brak kolizji ze ścianą dla masek `$02` i `$06`, oraz pełne przepływy zbierania obiektów `interactive` (+5 pkt, +5 energii) i `secret+interactive` (+10 pkt, +1 strzał).

## [2026-09-13] - Zamiana dźwięku zebrania sekretu na krótki "click"
- **Warstwa audio (`engine/sound.asm`)**:
  - Skrócono czas trwania efektu dźwiękowego zebrania sekretu do 3 klatek (`SECRET_CLICK_FRAMES = 3`).
  - Zastąpiono dwutonowy dzwonek perkusyjnym, krótkim impulsem typu "click" o opadającej głośności (ramka 1: `$08`, `$AE`; ramka 2: `$14`, `$A7`; ramka 3: wyciszenie).
- **Testy (`tests/test_secret_collision.py`)**:
  - Zaktualizowano asercję timera dźwięku zebrania do nowej długości efektu.

## [2026-09-13] - Obsługa obiektów typu Secret, punktacja SCORE i trwałość w rozgrywce
- **Baza danych i prekompilacja (`scripts/labirynt_builder.py`)**:
  - Rozszerzono macierz kolizji `screens_blocking` o bit 2 (`$04`) dla obiektów z flagą `secret: true`.
  - Dodano generowanie tablic `secret_objs_backup` (`secret_objs_total`, współrzędne, wymiary, wskaźniki do kafli i masek) na potrzeby resetu nowej gry.
- **Engine kolizji (`engine/flame_collision.asm`)**:
  - `check_dragon_blocking_collision`: odfiltrowano bit 0 (`and #$01`), uniemożliwiając fałszywe zderzenia ze ścianą przy kontakcie z sekretami.
  - `check_dragon_secret_collision` & `check_single_screen_secret`: zoptymalizowana detekcja kolizji smoka ($O(1)$) z sekretami na podstawie strumieniowanych buforów `blocking_col8/9`.
  - `erase_object_from_source_buffers`: wymazywanie zebranego sekretu bezpośrednio z `screens_vram` i `screens_blocking` w High RAM, gwarantujące brak odradzania się po respawnie smoka (`respawn_dragon`).
  - `add_score_1`: obsługa 4-cyfrowej arytmetyki dziesiętnej BCD w `SCORE` z propagacją przeniesień i odświeżaniem paska stanu (`update_bottom_status`).
  - `restore_all_secrets`: procedura przywracania oryginalnych kafli i masek sekretów z tablic backupowych przy rozpoczęciu nowej gry (`game_init`).
- **Warstwa audio (`engine/sound.asm`)**:
  - Dodano `start_secret_sound` i `update_secret_sound` – 12-klatkowy dwutonowy dzwonek zebrania na 4. kanale POKEY (`AUDF4`, `AUDC4`).
- **Scena gry (`scenes/game.asm`)**:
  - Wpięto `restore_all_secrets` w `game_init`.
  - Wpięto `check_dragon_secret_collision` przed sprawdzaniem przeszkód w `check_dragon_collisions`.
  - Wpięto `update_secret_sound` w pętli renderowania ramki `@render_frame`.
- **Testy automatyczne (`tests/test_secret_collision.py`)**:
  - Utworzono zestaw 5 testów integracyjnych w py65 weryfikujących detekcję, punktację BCD, brak kolizji ze ścianą, trwałość po śmierci smoka i odtwarzanie po restarcie gry.

## [2026-09-13] - Inicjalizacja dziennika
- Utworzono strukturę pliku HISTORY.md.