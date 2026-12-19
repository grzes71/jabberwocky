# Shifts Rotates

## 11.2 Bit Rotation Idioms (ROL / ROR / ASL / LSR)

### 9-bit rotate through carry

`ROL`/`ROR` are 9-bit rotates: carry is the extra bit (1 byte, 2 cycles):

```asm
        rol                    ; C -> bit0, bit7 -> C
        ror                    ; C -> bit7, bit0 -> C
```

Chain the memory forms for multi-byte rotates through carry:

```asm
        clc
        rol   lo               ; 16-bit rotate left through carry
        rol   hi
; 5 bytes, 12 cycles

        sec
        ror   hi               ; 16-bit rotate right through carry
        ror   lo
```

There is no `ROL X` / `ASL X`: the shift and rotate instructions only have
accumulator and memory addressing modes, so use a memory byte (or move X out
first).

### True 8-bit rotate left / right

An 8-bit rotate must not use the incoming carry, so preload it:

```asm
; 8-bit rotate left, A only
        cmp   #$80             ; C = bit7
        rol                    ; bit7 -> bit0
; 3 bytes, 4 cycles

; 8-bit rotate right, A only
        pha
        lsr                    ; C = bit0
        pla                    ; restores A; carry is preserved
        ror                    ; bit0 -> bit7
; 4 bytes, 11 cycles
```

### Two-position rotate left

`ASL` + `ROL` alone is **not** a rotate by two (bit 6 ends up in carry and bit 1
is lost). The correct A-only form puts the old bit 7 into bit 0 with `ADC #$80`
before the final `ROL`:

```asm
        asl                    ; C = b7, A = b6..b0,0
        adc   #$80             ; bit0 = b7, C = b6
        rol                    ; A = b5..b0,b7,b6 (rotate left by 2)
; 4 bytes, 6 cycles; C = NOT b6 afterwards
```

### 9-bit rotate-left via stack

Rotate `carry:A` left and still hand the caller its original carry back:

```asm
        php                    ; save P, including C
        asl                    ; bit7 -> C
        rol   buffer           ; buffer holds the upper bits of the rotated value
        plp                    ; restore the original carry
```

`PHP`=3, `ASL`=2, `ROL zp`=5, `PLP`=4, so 14 cycles in total. If the outgoing bit
is not needed, drop `PHP`/`PLP` and use `ASL` + `ROL` for a plain 9-bit shift
left of `buffer:A`.

### Garth Wilson nybble-swap (8 bytes, 12 cycles, A-only)

Each `ASL` + `ADC #$80` + `ROL` triple is a 2-bit rotate left of A, so two triples
swap the nibbles with no temporary byte, stack use, or table:

```asm
nyb_swap
        asl
        adc   #$80
        rol
        asl
        adc   #$80
        rol
; 8 bytes, 12 cycles; only A and the flags are used
```

### Two-byte rotate (16-bit)

```asm
        clc
        rol   lo               ; rotate C:hi:lo left through carry
        rol   hi

; ROR variant:
        sec
        ror   hi
        ror   lo
```

---
