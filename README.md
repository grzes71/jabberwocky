# Jabberwocky — Atari 8-bit (XL/XE)

Gra na komputery **Atari 800XL / 65XE** (procesor 6502, układy ANTIC, GTIA, POKEY) inspirowana poematem Lewisa Carrolla *"Jabberwocky"* (w polskim przekładzie Stanisława Barańczaka jako *"Żabrołak"*).

Projekt łączy tradycyjne programowanie w asemblerze 6502 (MADS) z nowoczesnym zautomatyzowanym potokiem budowania (Python 3, Pydantic, PySide6, pytest, py65), zintegrowanym środowiskiem edytorów GUI do tworzenia sprajtów, obiektów gry i labiryntów oraz oficjalnym statycznym portalem internetowym.

🌐 **Oficjalny portal gry:** [https://grzes71.github.io/jabberwocky/](https://grzes71.github.io/jabberwocky/)

![Game cover](/cover.png)

---

## Spis treści

- [Główne cechy](#główne-cechy)
- [Architektura silnika](#architektura-silnika)
- [Struktura projektu](#struktura-projektu)
- [Wymagania i narzędzia](#wymagania-i-narzędzia)
- [Instalacja i kompilacja](#instalacja-i-kompilacja)
- [Narzędzia wspomagające](#narzędzia-wspomagające)
  - [Labirynt Studio (Edytor ekranów i labiryntów)](#labirynt-studio-edytor-ekranów-i-labiryntów)
  - [Object Studio (Katalog obiektów gry)](#object-studio-katalog-obiektów-gry)
  - [Sprite Studio (Edytor grafiki PMG)](#sprite-studio-edytor-grafiki-pmg)
  - [Labirynt Builder (Kompilator świata)](#labirynt-builder-kompilator-świata)
  - [Charset Anim & Rotate Generators](#charset-anim--rotate-generators)
  - [Text Compiler](#text-compiler)
  - [SAP Music Extractor & Relocator](#sap-music-extractor--relocator)
  - [Portal Data Exporter](#portal-data-exporter)
  - [Oficjalny portal WWW i potok GitHub Pages](#oficjalny-portal-www-i-potok-github-pages)
  - [Memory Map Generator & Validator](#memory-map-generator--validator)
  - [Image Converter](#image-converter)
  - [Release Helper & CI/CD Pipeline](#release-helper--cicd-pipeline)
- [Mapa pamięci](#mapa-pamięci)
- [Testy](#testy)

---

## Główne cechy

- **Klasyczny target 6502**: Kod zoptymalizowany pod architekturę Atari XL/XE z zachowaniem oficjalnego zestawu instrukcji MOS 6502 oraz ścisłych reguł taktowania cykli i stron pamięci.
- **Wielostanowa maszyna stanów**:
  - `STATE_INTRO`: Scena narracyjna z poematem, polską czcionką i gradientami DLI (wyświetlana jednorazowo przy uruchomieniu gry, po czym następuje przejście do ekranu tytułowego po naciśnięciu FIRE lub automatycznym upływie 2-sekundowego limitu czasu).
  - `STATE_TITLE`: Główny ekran tytułowy w wysokiej rozdzielczości bitmapowej ze sprzętowym scroll-tickerem; naciśnięcie FIRE uruchamia bezpośrednio rozgrywkę.
  - `STATE_GAME`: Główny ekran rozgrywki z animowaną postacią smoka, zianiem ogniem, inercją i płynnym przewijaniem świata.
  - `STATE_GAME_OVER`: Ekran zakończenia obsługujący porażkę (utrata żyć, wyczerpanie energii smoka) oraz stan **VICTORY** po ukończeniu wszystkich poziomów (wersy poetyckie definiowane w `texts/game_over_fail.txt` i `texts/game_over_success.txt`); naciśnięcie FIRE przechodzi do ekranu `STATE_TOP_SCORES`.
  - `STATE_TOP_SCORES`: Tabela 10 najlepszych wyników wszech czasów (ranking, imię gracza, 4-cyfrowy wynik); naciśnięcie FIRE wraca bezpośrednio do `STATE_TITLE`.
  - `STATE_ENTER_NAME`: Ekran wprowadzania 5-znakowego imienia gracza za pomocą joysticka w przypadku zakwalifikowania wyniku do Top 10.
- **Zaawansowane wykorzystanie ANTIC & GTIA**:
  - **Tryb ANTIC F** (320×175, 1 bpp) na ekranie tytułowym z podziałem LMS (Load Memory Scan) omijającym granicę 4 KB bufora ekranu.
  - **Tryb ANTIC 2** (40×24 znakowy) w scenie Intro z przerwaniami **DLI (Display List Interrupt)** dynamicznie modyfikującymi rejestry koloru tekstu w locie linii rastra.
  - **Hybrydowy Display List** w grze: 1 linia ANTIC 2 (pasek energii) + 11 linii w podwójnie wysokim trybie **ANTIC 5** (pole akcji) + 1 linia ANTIC 2 (dolny pasek: LEVEL, SCORE, LIVES, SHOTS).
  - **Sprzętowe płynne przewijanie (ANTIC HSCROL)**: Płynny sub-pixelowy fine scroll co 1 zegar koloru z rejestrem `HSCROL` ($D404) oraz 48-bajtową geometrią wierszy (4 kolumny marginesu lewego, 40 kolumn widocznych, 4 kolumny bufora wyprzedzającego).
  - **Bufor kołowy akcji z per-row LMS (Mirror Ring Buffer)**: Bufor akcji 11 wierszy × 96 bajtów ($6000–$641F) z niezależnymi wskaźnikami LMS dla każdego wiersza w Display Liście oraz sprzętowym przesunięciem fine-scroll `HSCROL` ($D404). Zapewnia stabilne 50 FPS bez tearingu i bez konieczności kopiowania całego ekranu VRAM.
- **Płynność i strumieniowanie świata**:
  - **Wypiekanie ekranu pasami (Deferred Screen Baking)**: Kolejny ekran powstaje w tle pasami po 4 kolumny na klatkę (`bake_pending`, `execute_pending_bake`), od lewej do prawej, zawsze przed kolumnami wsuwanymi na planszę. Dzięki temu zmiana ekranu mieści się w czasie klatki PAL.
  - Płynne wstrzykiwanie kolejnych ekranów zdefiniowanych w labiryncie kolumna po kolumnie.
  - Ogon wygaszający (tail mode) po ostatnim ekranie poziomu i automatyczne przejście do kolejnego labiryntu z nakładką nazwy (`engine/level_name.asm`).
- **Animacja i fizyka sprajtów PMG (Player/Missile Graphics)**:
  - Wieloklatkowy dwukolorowy sprajt smoka Jabberwocky (nałożone Player 0 i Player 1, trzeci kolor z OR w GTIA; klatki i kolory z `sprites/jabberwocky-2bit.sprite.json`) z akumulatorem fazy 16-bit (format 8.8) zapewniającym płynne machanie skrzydłami skorelowane z prędkością lotu.
  - Fizyka ruchu pionowego i poziomego w arytmetyce stałoprzecinkowej (prędkość, akceleracja, hamowanie, inercja).
  - Zianie ogniem oparte na pociskach PMG (tryb 5th player, `COLPF3`), kolorowane przerwaniami DLI: żółte przy pysku, dalej pomarańczowe z czerwonymi brzegami (`dli_fire_row`), 8-klatkowa animacja rozszerzania i zwijania jęzora ognia z dedykowanymi efektami dźwiękowymi POKEY.
  - Pasek energii smoka ze stałoprzecinkowym przelicznikiem Bresenhama, automatyczną detekcją PAL/NTSC i zabezpieczeniem przed wyczerpaniem tuż po respawnie.
  - Dwufazowa sekwencja śmierci smoka (zanik luminancji + przesunięcie w lewo, eksplozja POKEY).
- **Interakcja ze światem i detekcja kolizji**:
  - **Detekcja kolizji co do piksela**: Smok ginie tylko wtedy, gdy jego widoczne piksele leżą na widocznych pikselach obiektu blokującego. Krótkie otarcie jest wybaczane na dystansie ok. 5 pikseli przewijania (5 klatek przy prędkości przelotowej, 2 przy maksymalnej), a kontakt z dekoracją nigdy nie prowadzi do kraksy.
  - Rozszerzona detekcja znajdziek i sekretów (w tym kolumna 7) zapewniająca bezbłędne zbieranie przy dynamicznym przewijaniu ekranu ze śledzeniem zebranych obiektów w maskach bitowych (`screen_obj_destroyed`).
  - Przeciwnicy (`engine/enemy.asm`): ptaki lecące z prawej do lewej na wysokości, na której smok był w chwili ich wlotu, rysowane graczami PMG 2 i 3. Ptak wlatuje, gdy jego ekran wypełni obraz, i znika, zanim wypełni go następny, więc na ekranie jest najwyżej jeden. Dotknięcie ptaka to kraksa, a zestrzelenie go ogniem daje 5 punktów. Rozmieszczenie i szybkość ustawia się w Labirynt Studio.
  - Niszczenie kruchych przeszkód zianiem ognia (`check_flame_object_collision`) z aktualizacją kafli w VRAM i punktacją.
- **Pełna ścieżka dźwiękowa CMC i efekty POKEY**:
  - Zintegrowany, zrelokowany odtwarzacz muzyczny CMC (`engine/cmc_player_reloc.asm` w `$9A00`, dane w `$9000`) ze ścieżką dźwiękową skomponowaną przez Andrzeja „Andy” Kidaja (2003, 3 podutwory: Intro/Title, Gameplay, Game Over).
  - Proceduralne efekty dźwiękowe POKEY (`engine/sound.asm`: ogień, kraksa, sekrety, odliczanie energii po ukończeniu poziomu) z automatycznym arbitrażem kanałów 3 i 4.
  - Dynamiczne zestawy znaków: animowane kafle otoczenia (woda/lawa) przełączane w locie rastra z generatora JSON (`chars/animated.json`).
- **Automatyczny Single Source of Truth (SSOT)**:
  - Definicje poziomów (`world/project.yaml`), obiektów (`world/objects.yaml`) i palet (`world/colors.yaml`) kompilowane skryptem Pythona do struktur asemblerowych SoA (Structure-of-Arrays).
  - Weryfikator pamięci sprawdzający kolizje segmentów i granice Zero Page w trakcie każdego `make`.
- **Oficjalny portal gry i telemetria WWW**:
  - Nowoczesny portal statyczny w technologii Astro, TypeScript i Tailwind CSS dostępny pod adresem [https://grzes71.github.io/jabberwocky/](https://grzes71.github.io/jabberwocky/).
  - Zasilany automatycznym potokiem eksportera JSON (`scripts/export_portal_data.py`) z interaktywnym World Explorerem (35 ekranów, 5 labiryntów), katalogiem 168 obiektów, odtwarzaczem animacji sprajtów, mapą pamięci 64 KB i archiwum wydań.

---

## Architektura silnika
 
```
       [ main.asm ]
            │
    ┌───────┴───────┐
    │  State Engine │ (Pętla główna zsynchronizowana z VBLANK RTCLOK)
    └───────┬───────┘
            ├── 1. STARTUP        --> scenes/intro.asm       (ANTIC Mode 2 + DLI, jednorazowo)
            ├── 2. STATE_TITLE    --> scenes/title.asm       (ANTIC Mode F + Mode 2 scroll)
            ├── 3. STATE_GAME     --> scenes/game.asm        (ANTIC 5 HSCROL + ANTIC 2 + PMG)
            ├── 4. GAME_OVER      --> scenes/gameover.asm    (Defeat / Victory)
            ├── 5. TOP_SCORES     --> scenes/top_scores.asm  (Tabela 10 najlepszych wyników)
            └── 6. ENTER_NAME     --> scenes/top_scores.asm  (Wprowadzanie 5-znakowego imienia)
```

Główna pętla gry działa w sposób deterministyczny w oparciu o synchronizację pionową (`RTCLOK`):
1. **Audio Update** (`Audio_Update`): Aktualizacja stanu odtwarzacza muzyki CMC oraz procedur efektów dźwiękowych POKEY.
2. **Input Poll** (`update_input`): Odczyt joysticka/przycisku Fire z detekcją zbocza opadającego.
3. **State Dispatcher** (`dispatch_state`): Obsługa przejść stanów (`*_init`) oraz klatki logiki (`*_run`: fizyka smoka, zianie ogniem, odroczone wypiekanie kafelków `execute_pending_bake`).
4. **Detekcja kolizji i zbieranie**: Obsługa kolizji z terenem co do piksela, niszczenia obiektów ogniem (`check_flame_object_collision`) i zbierania sekretów (`check_dragon_secret_collision`).
5. **VBLANK NMI** (`vblank_game`): Atomowa aktualizacja wskaźników per-row LMS bufora kołowego z lustrzanym powieleniem (`update_ring_dlist_lms`), synchronizacja sprzętowego rejestru `HSCROL` oraz obsługa paska energii.

---

## Struktura projektu

```
jabberwocky/
├── main.asm                 # Główny punkt wejścia, wektory RUNAD, pętla i Display Listy
├── hardware.asm             # Adresy rejestrów ANTIC, GTIA, POKEY, PIA i OS
├── zeropage.asm             # Alokacja zmiennych strony zerowej ($80-$8F)
├── Makefile                 # Reguły budowania, weryfikacji i uruchamiania
├── requirements.txt         # Zależności narzędzi w Pythonie
│
├── engine/                  # Podsystemy silnika gry (6502 ASM)
│   ├── enemy.asm            # Przeciwnicy: ruch, rysowanie, kontakt ze smokiem i ogniem
│   ├── flame_collision.asm  # Detekcja kolizji ognia i smoka (przeszkody, sekrety)
│   ├── level_name.asm       # Nakładka graficzna nazwy poziomu
│   ├── charset_anim.asm     # Silnik animacji zestawu znaków w VRAM
│   ├── sound.asm            # Generator efektów dźwiękowych POKEY
│   ├── music.asm            # Wrapper odtwarzacza CMC i obsługa podutworów
│   └── cmc_player_reloc.asm # Zrelokowany sterownik odtwarzacza CMC ($9A00)
│
├── scenes/                  # Moduły poszczególnych scen (6502 ASM)
│   ├── title.asm            # Ekran tytułowy
│   ├── intro.asm            # Wprowadzenie i wyświetlanie wiersza (DLI)
│   ├── game.asm             # Logika gry, fizyka PMG, płynny scrolling (bufor kołowy z per-row LMS), streaming ekranów
│   ├── gameover.asm         # Ekran końca gry (Porażka / Sukces)
│   ├── top_scores.asm       # Tabela 10 najlepszych wyników i edycja imienia joystickiem
│   └── text_utils.asm       # Procedury wypisywania i konwersji znaków ATASCII/Internal
│
├── world/                   # Źródłowe definicje świata gry (SSOT)
│   ├── project.yaml         # Definicje ekranów i labiryntów (poziomów)
│   ├── objects.yaml         # Katalog obiektów gry (rozmiary 2x2, flagi, punkty)
│   └── colors.yaml          # Palety kolorów Atari (ANTIC Mode 5)
│
├── chars/                   # Konfiguracje obrotu i animacji znaków
│   ├── animated.json        # Definicje klatek animacji znaków
│   └── rotated.json         # Definicje wariantów obróconych kafli
│
├── labirynt_studio/         # Narzędzie GUI (PySide6) do projektowania ekranów i labiryntów
├── object_studio/           # Narzędzie GUI (PySide6) do edycji katalogu obiektów
├── sprite_studio/           # Narzędzie GUI (PySide6) do edycji sprajtów PMG
│
├── scripts/                 # Narzędzia potoku budowania (Python)
│   ├── labirynt_builder.py  # Kompilator world/project.yaml do gen/world_data.asm i tiles
│   ├── compile_sprites.py   # Kompilator definicji JSON sprajtów do MADS ASM
│   ├── compile_texts.py     # Kompilator tekstów narracyjnych
│   ├── convert_image.py     # Konwerter grafik (ANTIC Mode F)
│   ├── extract_sap.py       # Ekstraktor i relokator muzyki CMC z kontenera SAP
│   ├── export_portal_data.py # Generator zwalidowanych raportów JSON portalu WWW
│   ├── gen_animated_charset.py # Generator tablic animacji zestawu znaków
│   ├── gen_rotated_charset.py  # Generator wariantów obróconych znaków
│   ├── generate_memory_map.py  # Analizator symboli MADS i walidator pamięci
│   └── release_helper.py    # Narzędzie CI/CD: semver, changelog i automatyzacja wydań
│
├── sprites/                 # Źródłowe definicje sprajtów (JSON)
├── fonts/                   # Zestawy czcionek Atari (1024 bajty)
│   ├── text.fnt             # Czcionka tekstowa z polskimi diakrytykami
│   └── game.fnt             # Zestaw znaków kafli pola gry (ANTIC Mode 4/5)
├── texts/                   # Teksty źródłowe scen
│   ├── title.txt            # Wiersz do sceny intro
│   ├── scroll.txt           # Tekst paska przewijanego w scenie tytułowej
│   ├── game_over_fail.txt   # Tekst poetycki porażki
│   └── game_over_success.txt # Tekst poetycki zwycięstwa
├── img/                     # Źródłowe pliki graficzne
├── music/                   # Źródłowe pliki muzyczne
│   └── music.sap            # Kontener SAP z muzyką CMC (Andrzej Kidaj, 2003)
├── website/                 # Oficjalny portal gry (Astro, TypeScript, Tailwind CSS)
├── reports/                 # Generowane raporty JSON portalu (reports/portal/)
├── docs/                    # Dokumentacja i generowane raporty pamięci
│   ├── memory_map.txt       # Czytelne podsumowanie mapy pamięci i wolnej przestrzeni
│   └── memory_map.json      # Maszynowy model alokacji segmentów
├── tests/                   # Zestaw testów jednostkowych i emulacyjnych py65 (pytest)
└── gen/                     # Pliki generowane automatycznie (nie edytować!)
```

---

## Wymagania i narzędzia

Do zbudowania projektu i uruchomienia narzędzi potrzebne są:

1. **Asembler MADS**: [Mad-Assembler](http://mads.atari8.info/) w wersji 2.1.6 lub nowszej.
2. **Emulator Atari**: [Altirra](https://www.virtualdub.org/altirra.html) (lub inny emulator Atari 8-bit obsługujący pliki `.xex`).
3. **Python**: Wersja 3.10 lub nowsza.
4. **GNU Make**: W środowisku Windows (np. z Git Bash, MSYS2 lub MinGW) lub Linux/macOS.
5. **Node.js**: Wersja 20 lub nowsza (wymagana do lokalnego budowania portalu `website/`).

---

## Instalacja i kompilacja

### 1. Przygotowanie środowiska Python

```bash
# Utworzenie wirtualnego środowiska
python -m venv .venv

# Aktywacja środowiska (Windows PowerShell)
.\\.venv\\Scripts\\Activate.ps1

# Aktywacja środowiska (Linux/macOS)
source .venv/bin/activate

# Instalacja zależności
pip install -r requirements.txt
```

### 2. Konfiguracja ścieżek

W pliku `Makefile` zdefiniowane są domyślne ścieżki do asemblera i emulatora:
```makefile
MADS    ?= c:/Apps/Mad-Assembler-2.1.6/bin/windows_x86_64/mads.exe
ALTIRRA ?= C:/Apps/Altirra-4.40/Altirra64.exe
```
Możesz je dostosować w pliku `Makefile` lub przekazać jako zmienne środowiskowe / argumenty wywołania `make`.

### 3. Cele `make`

| Polecenie | Opis |
| :--- | :--- |
| `make` / `make all` | Buduje zasoby, kompiluje świat gry, asembluje `jabberwocky.xex` oraz weryfikuje mapę pamięci (`check_memory`) |
| `make assets` | Konwertuje grafiki, sprajty, teksty oraz ekstraktuje muzykę CMC (`img/`, `sprites/`, `texts/`, `music/`) |
| `make data` | Kompiluje `world/project.yaml`, `world/objects.yaml`, `world/colors.yaml` oraz generuje obrócone i animowane znaki |
| `make xex` | Buduje sam plik binarny `jabberwocky.xex` |
| `make check_memory` | Generuje raport pamięci `docs/memory_map.txt` oraz `docs/memory_map.json` |
| `make portal_data` | Generuje i waliduje raporty JSON portalu (`reports/portal/` oraz `website/src/data/`) |
| `make test` | Uruchamia pełny zestaw testów `pytest` (w tym emulację py65) |
| `make run` | Buduje projekt i uruchamia go w emulatorze Altirra |
| `make clean` | Usuwa pliki binarne oraz katalog `gen/` |
| `make help` | Wyświetla listę dostępnych celów |

---

## Narzędzia wspomagające

### Labirynt Studio (Edytor ekranów i labiryntów)
Aplikacja desktopowa napisana w **PySide6** dedykowana do projektowania poziomów w trybie ANTIC Mode 5:
- Wizualizacja siatki 40×11 znaków w proporcjach trybu ANTIC 5: każda linia znaku zajmuje dwie linie obrazu, więc piksele są kwadratowe jak w grze.
- Układanie obiektów na siatce 2×2 znaki metodą Drag & Drop.
- Podgląd w kolorach wybranego labiryntu z palety Atari (PAL) i w foncie `fonts/game.fnt`.
- Kolory labiryntu: cztery przyciski pod „Podglądem” otwierają paletę Atari i ustawiają kolory PF0, PF1, PF2 i PF3 (znaki w inwersie) wybranego labiryntu. Tło jest zawsze czarne. „Domyślne kolory” przywraca kolory z `world/colors.yaml`.
- Zarządzanie ekranami oraz sekwencjami labiryntów z walidacją spójności.
- Przeciwnicy: pod listą „Ekrany w labiryncie” można przypisać do zaznaczonej pozycji jednego przeciwnika z `sprites/enemies-2bit.sprite.json` i jego szybkość (wolno, średnio, szybko). Przypisanie należy do pozycji w labiryncie, więc ten sam ekran może mieć w każdym miejscu innego przeciwnika.
- Podgląd labiryntu: przycisk „Podgląd” pod listą labiryntów pokazuje cały labirynt na pełnym ekranie, tak jak w grze (bez smoka i przeciwników). Klawisze lewo/prawo przewijają, Esc zamyka. Podgląd zaczyna się od zaznaczonego ekranu.
- Kliknięcie ekranu na liście „Ekrany w labiryncie” wybiera go na liście „Ekrany” i otwiera do edycji.
- Bezpośredni zapis i odczyt formatu `world/project.yaml`.

Uruchomienie:
```bash
python -m labirynt_studio.main
```

### Object Studio (Katalog obiektów gry)
Narzędzie GUI do definiowania obiektów gry umieszczanych w labiryntach:
- Konfiguracja wymiarów w siatce 2×2 znaki, kodów kafli z zestawu znaków oraz flag fizyki (np. kolizyjne, zniszczalne, znajdźki).
- Podgląd wyglądu obiektu w czasie rzeczywistym.
- Zapis do pliku `world/objects.yaml`.

Uruchomienie:
```bash
python -m object_studio.main
```

### Sprite Studio (Edytor grafiki PMG)
Aplikacja desktopowa w PySide6 do projektowania wieloklatkowych sprajtów PMG Atari:
- Siatka edycyjna z podglądem pikseli PMG (pojedyncza i podwójna szerokość).
- Obsługa wielu klatek animacji z kontrolą czasu trwania i podglądem na żywo.
- Import obrazów rastrowych z dopasowaniem luminancji, kadrowaniem i skalowaniem proporcji.
- Import indeksowanych PNG (do 4 kolorów) z mapowaniem indeksu koloru na bity obu sprajtów (domyślnie 0→00, 1→01, 2→10, 3→11; pierwszy bit to pierwszy sprajt) i z podglądem w kolorach Atari wstępnie dobranych z palety PNG.
- Hot spot klatki: przycisk „Hot Spot (H)” włącza zaznaczanie jednego piksela (lewy przycisk myszy ustawia, prawy usuwa). Punkt zapisuje się w pliku sprajta jako `"hotspot": {"x": …, "y": …}` i przesuwa się razem z obrazem przy odbiciu i przesunięciu. W sprajcie smoka hot spot wyznacza początek ognia i musi być ustawiony w każdej klatce.
- Eksport do formatu JSON kompilowanego przez `scripts/compile_sprites.py`.

Uruchomienie:
```bash
python -m sprite_studio.main
```

### Labirynt Builder (Kompilator świata)
Skrypt `scripts/labirynt_builder.py` automatycznie wywoływany przez `make data`:
- Parsuje `world/project.yaml`, `world/objects.yaml` oraz `world/colors.yaml`.
- Eksportuje definicje palety ekranu akcji każdego labiryntu (`labyrinths_color_pf0`..`pf3`) z pola `colors` w `project.yaml`, a gdy koloru tam nie ma, z `colors.yaml`. Kolor tła (`world_color_bk`) jest wspólny.
- Wypieka 440-bajtowe bufory znakowe VRAM każdego ekranu.
- Generuje tablice SoA (Structure-of-Arrays) z kodami obiektów, spakowanymi współrzędnymi 2×2 oraz katalogiem labiryntów do `gen/world_data.asm`.
- Generuje tablice definicji kafli składowych obiektów do szybkiego wyszukiwania kolizyjnego w `gen/world_obj_tiles.asm`.

### Charset Anim & Rotate Generators
Skrypty `scripts/gen_animated_charset.py` oraz `scripts/gen_rotated_charset.py`:
- Generują klatki animowanych kafli w locie rastra na podstawie `chars/animated.json` do `gen/animated_chars.asm`.
- Przygotowują warianty obróconych kafli z `chars/rotated.json` do `gen/rotated_chars_*.asm`.

### Text Compiler
Skrypt `scripts/compile_texts.py` kompiluje teksty narracyjne UTF-8 do wewnętrznych kodów wyświetlania ANTIC:
- Obsługuje polskie znaki diakrytyczne (mapowane na znaki w zestawie czcionki `fonts/text.fnt`).
- Generuje dyrektywy MADS dla wiersza intro (`texts/title.txt`), scroll-tickera (`texts/scroll.txt`) oraz poetyckich ekranów zakończenia (`texts/game_over_fail.txt`, `texts/game_over_success.txt`).
- Automatycznie eksportuje etykiety linii tekstu oraz wspiera dynamiczne centrowanie tekstu w scenach gry.

### SAP Music Extractor & Relocator
Skrypt `scripts/extract_sap.py` wywoływany automatycznie przez `make assets`:
- Parsuje nagłówek i strumień binarny kontenera SAP (Type C).
- Wyodrębnia moduł muzyczny Chaos Music Composer (CMC).
- Relokuje wewnętrzną tablicę 16-bitowych wskaźników instrumentów i wzorców do docelowego adresu w pamięci RAM Atari (`$9000`), zapisując gotowy blok do `gen/music.cmc`.

### Portal Data Exporter
Skrypt `scripts/export_portal_data.py` wywoływany przez `make portal_data`:
- Eksportuje kompletne, zwalidowane za pomocą modeli **Pydantic v2** raporty JSON do `reports/portal/` oraz `website/src/data/`:
  - `game.json`: metadane, poetycka fabuła, mechanika gry i sterowanie.
  - `world.json`: dane 5 labiryntów i 35 plansz z wypieczoną pamięcią VRAM i siatkami kolizji.
  - `objects.json`: katalog 168 obiektów z tagami, flagami i kafelkami.
  - `sprites.json`: klatki i wiersze pikseli sprajta smoka.
  - `assets.json`: metadane fontów, grafik i animowanych znaków.
  - `music.json`: metadane SAP, podutwory CMC i katalog efektów POKEY.
  - `memory.json`: alokacje segmentów, bufor kołowy, bufor PMG, Zero Page i suma kontrolna SHA-256.
  - `releases.json` i `latest.json`: archiwum wydań i najnowsza binarka.

### Oficjalny portal WWW i potok GitHub Pages
Katalog `website/` zawiera kompletną aplikację internetową zbudowaną w oparciu o **Astro 4**, **TypeScript** i **Tailwind CSS**:
- 10 podstron: Strona główna, Gra i sterowanie, World Explorer (z interaktywną siatką planszy), Katalog obiektów, Galeria sprajtów (z animowanym odtwarzaczem klatek), Muzyka i dźwięk, Mapa pamięci 64 KB, Architektura techniczna, Wydania oraz Historia projektu.
- Dedykowany workflow GitHub Actions (`.github/workflows/portal-deploy.yml`) automatycznie buduje binarkę, generuje telemetrię i publikuje stronę na GitHub Pages pod adresem `https://grzes71.github.io/jabberwocky/`.

### Memory Map Generator & Validator
Skrypt `scripts/generate_memory_map.py` integruje się bezpośrednio z procesem asemblacji:
- Analizuje pliki symboli (`.lab`) i listingu (`.lst`) generowane przez MADS.
- Wykrywa nakładanie się segmentów kodu, tablic danych i buforów ekranu.
- Pilnuje restrykcji sprzętowych:
  - Zakaz alokacji zmiennych użytkownika w systemowej stronie zerowej OS (`$00`-`$7F`).
  - Zakaz naruszania pamięci OS ROM i rejestrów I/O (`$C000`-`$DFFF`).
- Przy wykryciu kolizji przerywa proces `make` z kodem błędu > 0.

### Image Converter
Skrypt `scripts/convert_image.py` wykorzystuje bibliotekę `atari-image-converter` do przygotowania 1-bitowej bitmapy dla trybu ANTIC F (320×175 pikseli), dopasowując układ danych bezpośrednio do Display Listy silnika.

### Release Helper & CI/CD Pipeline
Skrypt `scripts/release_helper.py` automatyzuje proces wersjonowania i wydań w GitHub Actions (`.github/workflows/release.yml`):
- Parsuje historię commitów i tytuły PR zgodnie ze specyfikacją Conventional Commits.
- Automatycznie wyznacza skok wersji semantycznej (major, minor, patch).
- Aktualizuje wersję gry w pasku przewijanym `texts/scroll.txt`.
- Generuje changelog wydań i zarządza tagami wydań w repozytorium.

---

## Mapa pamięci

Projekt zachowuje pełną izolację pamięci OS oraz precyzyjną alokację buforów. Poniżej tylko najważniejsze granice — pełna, zawsze aktualna mapa generowana jest po każdej kompilacji:

- **Zero Page:** `$80` – `$8F` zajęte przez zmienne użytkownika (`PTR_SRC`, `PTR_DST`, `ZP_TMP`, `PTR_BLK`, `PTR_COLL` oraz używane tylko w VBI `PTR_GLYPH7`–`PTR_GLYPH9`); `$90` – `$FF` wolne. Strona systemowa `$00` – `$7F` pozostaje nietykalna.
- **RAM użytkownika:** `$0800` – `$BFFF` (kod silnika, VRAM, czcionki, Display Listy, dane świata, muzyka CMC, bufory tekstowe).
- **OS ROM i rejestry I/O:** `$C000` – `$DFFF` — **naruszenie zabronione**; BASIC ROM jest wyłączany przez `PORTB` (bit 1), co udostępnia `$A000` – `$BFFF`.
- **Zarezerwowane w czasie działania (tylko equaty, bez `org`):** PMG `$2000` – `$27FF`, bufor kołowy akcji `$6000` – `$641F`, pasek statusu `$6420` – `$646F` — nie umieszczaj tam nowych segmentów, nawet jeśli walidator zgłasza w tych obszarach wolne miejsce.

Pełny raport (segmenty, luki i pozostały headroom) generuje `scripts/generate_memory_map.py` i zapisuje w [docs/memory_map.txt](docs/memory_map.txt) oraz [docs/memory_map.json](docs/memory_map.json).

---

## Testy

Projekt posiada rozbudowany zestaw testów automatycznych (aktualną liczbę zwraca `pytest --collect-only -q`) weryfikujących poprawność narzędzi oraz kod 6502 za pomocą emulacji py65:
- Testy kompilatorów zasobów: sprajtów, tekstów, obracania i animacji znaków, ekstraktora muzyki CMC oraz kompilatora labiryntów (`compile_sprites`, `compile_texts`, `extract_sap`, `labirynt_builder`, `gen_animated_charset`, `gen_rotated_charset`).
- Testy eksportera telemetrii portalu i walidacji schematów Pydantic (`export_portal_data`, `tests/test_portal_data.py`).
- Testy asystenta wydań i reguł semver (`scripts/release_helper.py`).
- Testy spójności modeli danych, kolorów, walidatorów `world/` oraz edytorów GUI (Studio).
- Testy emulacyjne 6502 (py65) weryfikujące:
  - Przejścia scen (`scenes/intro.asm`, `scenes/title.asm`, `scenes/game.asm`, `scenes/gameover.asm`, `scenes/top_scores.asm`), w tym natychmiastowe wygaszanie po FIRE oraz 2-sekundowy limit czasu na ekranie Intro.
  - Sprzętowe płynne przewijanie ekranu (`HSCROL` $D404, cykl `3 -> 2 -> 1 -> 0 -> 3`) z buforem kołowym akcji (Mirror Ring Buffer `$6000–$641F`), wskaźnikami per-row LMS i synchronizacją VBLANK.
  - Czas każdej klatki przelotu względem budżetu PAL oraz zgodność kolumn wsuwanych na planszę z danymi świata (`tests/test_smooth_scrolling.py`).
  - Niewidoczną przebudowę poziomu po kraksie i zgodność danych portalu z silnikiem (`tests/test_level_rebuild.py`).
  - Wyliczanie czasu energii smoka, ubytek energii, zapobieganie natychmiastowej śmierci po respawnie oraz restart poziomu.
  - Detekcję kolizji smoka z przeszkodami oraz całe przeloty porównywane z modelem pikselowym GTIA (`tests/flight_sim.py`).
  - Niszczenie przeszkód przez ogień smoka (`check_flame_object_collision`) i dynamiczną aktualizację kafli VRAM.
  - Zbieranie sekretów i obiektów interaktywnych (`check_dragon_secret_collision`) ze śledzeniem zebranych obiektów w masce bitowej (`screen_obj_destroyed`) dla każdego ekranu.
  - Animację zestawów znaków w locie rastra (`charset_anim.asm`).
  - Rysowanie i dynamiczne odświeżanie dolnego paska stanu (`LEVEL:01 SCORE:0000 LIVES:03 SHOTS:01`) z kolorowaniem za pomocą sprajtów i missila PMG (x4 width).
  - Wyświetlanie nakładki nazwy poziomu (`level_name.asm`).
  - Przejście do stanu zakończenia gry z powodem VICTORY (`REASON_SUCCESS`) lub DEFEAT z dopasowaniem kolorów tła i ramki.
  - Tabelę 10 najlepszych wyników (`TOP SCORES`), sortowanie, przesuwanie w dół (shift-down) oraz wprowadzanie 5-znakowego imienia joystickiem (`ENTER NAME`).
- Testy negatywne wykrywające próby kolizji i przekroczenia granic pamięci.

Uruchomienie:
```bash
make test
# lub bezpośrednio:
pytest tests -v
```

