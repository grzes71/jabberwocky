# Makefile — Jabberwocky
# Atari 800 XL / 65 XE

# ---- Narzędzia ----
MADS      ?= c:/Apps/Mad-Assembler-2.1.6/bin/windows_x86_64/mads.exe
ALTIRRA   ?= C:/Apps/Altirra-4.40/Altirra64.exe

ifeq ($(wildcard $(CURDIR)/.venv/Scripts/python.exe),)
    PYTHON ?= python
else
    PYTHON ?= $(CURDIR)/.venv/Scripts/python.exe
endif

# ---- Cross-platform: wykrywanie OS ----
ifeq ($(OS),Windows_NT)
    RM    := cmd /c del /q
    RMDIR := cmd /c rmdir /s /q
    MKDIR := mkdir
else
    RM    := rm -f
    RMDIR := rm -rf
    MKDIR := mkdir -p
endif

# ---- Pliki ----
ASM_MAIN       := main.asm
ASM_HW         := hardware.asm
ASM_ZP         := zeropage.asm
ASM_SCENES     := $(wildcard scenes/*.asm)
FONT_DEFAULT   := fonts/text.fnt
TEXT_TITLE     := texts/title.txt
XEX_OUT        := jabberwocky.xex
GEN_DIR        := gen

IMG_TITLE      := img/title.png
TITLE_BIN      := $(GEN_DIR)/title.bin
CONVERT_SCRIPT := scripts/convert_image.py

SPRITE_JSON    := sprites/jabberwocky-2bit.sprite.json
DRAGON_ASM     := $(GEN_DIR)/dragon_sprite.asm
SPRITE_SCRIPT  := scripts/compile_sprites.py

ENEMIES_JSON   := sprites/enemies-2bit.sprite.json
ENEMIES_ASM    := $(GEN_DIR)/enemy_sprites.asm

# ---- Cele ----
PORTAL_SCRIPT  := scripts/export_portal_data.py
REPORTS_DIR    := reports/portal
WEBSITE_DATA   := website/src/data

.PHONY: all xex assets data check_memory portal_data clean run test help

all: $(XEX_OUT) check_memory

xex: $(XEX_OUT)

MAP_SCRIPT     := scripts/generate_memory_map.py
DOCS_DIR       := docs
MAP_TXT        := $(DOCS_DIR)/memory_map.txt
MAP_JSON       := $(DOCS_DIR)/memory_map.json

TEXT_DIR       := texts
TEXT_SRC       := $(wildcard $(TEXT_DIR)/*.txt)
TEXT_SCRIPT    := scripts/compile_texts.py
TEXT_GEN_ASM   := $(GEN_DIR)/intro_text.asm $(GEN_DIR)/title_scroll_text.asm $(GEN_DIR)/game_over_fail_text.asm $(GEN_DIR)/game_over_success_text.asm

$(TEXT_GEN_ASM): $(TEXT_SRC) $(TEXT_SCRIPT)
	@echo "=== Kompilacja tekstów $(TEXT_DIR)/ do $(GEN_DIR)/ (scripts/compile_texts.py) ==="
	$(PYTHON) $(TEXT_SCRIPT) --texts-dir $(TEXT_DIR) --gen-dir $(GEN_DIR)

$(TITLE_BIN): $(IMG_TITLE) $(CONVERT_SCRIPT)
	@echo "=== Konwersja $(IMG_TITLE) do $(TITLE_BIN) (atari-image-converter, ANTIC F 320x175) ==="
	$(PYTHON) $(CONVERT_SCRIPT) -i $(IMG_TITLE) -o $(TITLE_BIN) --width 320 --height 175 --mode F

$(DRAGON_ASM): $(SPRITE_JSON) $(SPRITE_SCRIPT)
	@echo "=== Kompilacja sprajta $(SPRITE_JSON) do $(DRAGON_ASM) ==="
	$(PYTHON) $(SPRITE_SCRIPT) -i $(SPRITE_JSON) -o $(DRAGON_ASM)

$(ENEMIES_ASM): $(ENEMIES_JSON) $(SPRITE_SCRIPT)
	@echo "=== Kompilacja przeciwnikow $(ENEMIES_JSON) do $(ENEMIES_ASM) ==="
	$(PYTHON) $(SPRITE_SCRIPT) --all -i $(ENEMIES_JSON) -o $(ENEMIES_ASM) --prefix enemies

MUSIC_SAP      := music/music.sap
MUSIC_CMC      := $(GEN_DIR)/music.cmc
SAP_SCRIPT     := scripts/extract_sap.py

$(MUSIC_CMC): $(MUSIC_SAP) $(SAP_SCRIPT)
	@echo "=== Ekstrakcja i relokacja muzyki SAP $(MUSIC_SAP) do $(MUSIC_CMC) ==="
	$(PYTHON) $(SAP_SCRIPT) -i $(MUSIC_SAP) -o $(MUSIC_CMC) --target-address 0x9000

assets: $(TITLE_BIN) $(DRAGON_ASM) $(ENEMIES_ASM) $(TEXT_GEN_ASM) $(MUSIC_CMC)

PROJECT_YAML    := world/project.yaml
OBJECTS_YAML    := world/objects.yaml
COLORS_YAML     := world/colors.yaml
WORLD_SCRIPT    := scripts/labirynt_builder.py
WORLD_GEN_ASM   := $(GEN_DIR)/world_data.asm
OBJ_TILES_GEN_ASM := $(GEN_DIR)/world_obj_tiles.asm
FONT_GAME       := fonts/game.fnt

ROT_CHARS_JSON      := chars/rotated.json
ROT_SCRIPT          := scripts/gen_rotated_charset.py
ROT_CHARS_GLOBAL_ASM:= $(GEN_DIR)/rotated_chars_global.asm
ROT_CHARS_PROC_ASM  := $(GEN_DIR)/rotated_chars_proc.asm

ANIM_CHARS_JSON     := chars/animated.json
ANIM_SCRIPT         := scripts/gen_animated_charset.py
ANIM_CHARS_ASM      := $(GEN_DIR)/animated_chars.asm
ASM_ENGINE          := $(wildcard engine/*.asm)

$(ROT_CHARS_GLOBAL_ASM) $(ROT_CHARS_PROC_ASM): $(ROT_CHARS_JSON) $(ROT_SCRIPT)
	@echo "=== Generowanie tablic obrotu znakow $(ROT_CHARS_JSON) do $(GEN_DIR)/ ==="
	$(PYTHON) $(ROT_SCRIPT) -i $(ROT_CHARS_JSON) -g $(ROT_CHARS_GLOBAL_ASM) -p $(ROT_CHARS_PROC_ASM)

$(ANIM_CHARS_ASM): $(ANIM_CHARS_JSON) $(ANIM_SCRIPT)
	@echo "=== Generowanie tablic animacji znakow $(ANIM_CHARS_JSON) do $(ANIM_CHARS_ASM) ==="
	$(PYTHON) $(ANIM_SCRIPT) -i $(ANIM_CHARS_JSON) -o $(ANIM_CHARS_ASM) --charset-base 0x6800

data: $(WORLD_GEN_ASM) $(OBJ_TILES_GEN_ASM) $(ROT_CHARS_GLOBAL_ASM) $(ROT_CHARS_PROC_ASM) $(ANIM_CHARS_ASM)

$(WORLD_GEN_ASM) $(OBJ_TILES_GEN_ASM): $(PROJECT_YAML) $(OBJECTS_YAML) $(COLORS_YAML) $(ENEMIES_JSON) $(WORLD_SCRIPT)
	@echo "=== Kompilacja swiata $(PROJECT_YAML) do $(WORLD_GEN_ASM) (scripts/labirynt_builder.py) ==="
	$(PYTHON) $(WORLD_SCRIPT) --project $(PROJECT_YAML) --objects $(OBJECTS_YAML) --colors $(COLORS_YAML) --enemies $(ENEMIES_JSON) --output $(WORLD_GEN_ASM) --tiles-output $(OBJ_TILES_GEN_ASM)

$(XEX_OUT): $(ASM_MAIN) $(ASM_HW) $(ASM_ZP) $(ASM_SCENES) $(ASM_ENGINE) $(FONT_DEFAULT) $(FONT_GAME) $(TITLE_BIN) $(DRAGON_ASM) $(ENEMIES_ASM) $(TEXT_GEN_ASM) $(WORLD_GEN_ASM) $(OBJ_TILES_GEN_ASM) $(ROT_CHARS_GLOBAL_ASM) $(ROT_CHARS_PROC_ASM) $(ANIM_CHARS_ASM) $(MUSIC_CMC)
	@echo "=== Asemblacja $(ASM_MAIN) do $(XEX_OUT) (MADS) ==="
	$(MADS) $(ASM_MAIN) -o:$(XEX_OUT) -l:$(GEN_DIR)/jabberwocky.lst -t:$(GEN_DIR)/jabberwocky.lab

portal_data: check_memory $(PORTAL_SCRIPT)
	@echo "=== Generowanie raportow JSON portalu (scripts/export_portal_data.py) ==="
	$(PYTHON) $(PORTAL_SCRIPT) --out-dir $(REPORTS_DIR) --astro-data-dir $(WEBSITE_DATA)

check_memory: $(XEX_OUT) $(MAP_SCRIPT)
	@echo "=== Weryfikacja i generowanie mapy pamieci ==="
	$(PYTHON) $(MAP_SCRIPT) --input $(GEN_DIR)/jabberwocky.lab --out-text $(MAP_TXT) --out-json $(MAP_JSON)

test: $(XEX_OUT)
	@echo "=== Uruchamianie testow pytest ==="
	$(PYTHON) -m pytest tests -v

run: $(XEX_OUT)
	@echo "=== Uruchamianie w emulatorze Altirra ==="
	$(ALTIRRA) $(XEX_OUT)

clean:
	@echo "=== Sprzątanie plików wygenerowanych ==="
ifeq ($(OS),Windows_NT)
	-@cmd /c if exist $(XEX_OUT) del /q /f $(XEX_OUT)
	-@cmd /c if exist $(GEN_DIR) rmdir /s /q $(GEN_DIR)
else
	-rm -f $(XEX_OUT)
	-rm -rf $(GEN_DIR)
endif

help:
	@echo "Dostępne cele:"
	@echo "  make              - buduje $(XEX_OUT) oraz weryfikuje mape pamieci"
	@echo "  make assets       - konwertuje grafiki, sprajty i teksty"
	@echo "  make data         - kompiluje swiat, obiekty i zestawy znakow"
	@echo "  make check_memory - generuje i weryfikuje docs/memory_map.txt i json"
	@echo "  make portal_data  - generuje i waliduje raporty JSON portalu"
	@echo "  make test         - uruchamia testy jednostkowe (pytest)"
	@echo "  make clean        - usuwa wygenerowane pliki ($(XEX_OUT), $(GEN_DIR)/)"
	@echo "  make run          - uruchamia $(XEX_OUT) w Altirra"
	@echo "  make help         - ta pomoc"
