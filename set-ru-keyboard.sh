#!/bin/sh
# Русская раскладка в GUI antiX: us,ru с переключением Ctrl+Shift.
# Alt не используем: в scrcpy он служит MOD и может перехватываться.
# Сначала сбрасываем опции из /etc/default/keyboard, чтобы не дублировать их.
setxkbmap -layout us,ru -option ''
setxkbmap -option grp:ctrl_shift_toggle,terminate:ctrl_alt_bksp,grp_led:scroll
