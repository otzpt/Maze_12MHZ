# MicroPython basics

MicroPython is Python 3 for microcontrollers. It runs on boards such as the Raspberry Pi
Pico (RP2040) and the ESP32. It does not run on an Arduino Uno.
Examples here assume a Pico. Pin numbers are the GPIO numbers (GP15 is `15`), not the
physical pin numbers on the board.

A program is a normal `.py` file. The board runs `main.py` on its own at power-on.
There is no `setup()`/`loop()`: code at the top runs once, and a `while True:` loop
runs forever.

```python
# setup: runs once
from machine import Pin

# loop: runs forever
while True:
    pass
```

## 0. Getting code onto the board

1. Flash the MicroPython firmware (a `.uf2` file for the Pico) from
   https://micropython.org/download/
2. Use Thonny (easiest, has a "MicroPython (Raspberry Pi Pico)" interpreter option), or
   `mpremote` from the terminal:

```sh
pip install --user mpremote
mpremote run blink.py          # run a file without saving it on the board
mpremote cp main.py :main.py   # save it, runs at every power-on
mpremote repl                  # interactive prompt, Ctrl+] to quit
```

In the REPL: `Ctrl+C` stops the running program, `Ctrl+D` does a soft reset.

## 1. First program: blink the LED

```python
from machine import Pin
import time

led = Pin("LED", Pin.OUT)   # on-board LED (Pin(25) on the plain Pico, also works)

while True:
    led.on()
    time.sleep_ms(500)
    led.off()
    time.sleep_ms(500)
```

No `;` and no `{ }`. Blocks are defined by indentation (4 spaces). A wrong indent is an
error. Comments: `# line`.

## 2. Variables and types

No type declarations. The value decides the type.

| Type    | Holds                          | Example                 |
|---------|--------------------------------|-------------------------|
| `int`   | whole number, no size limit    | `speed = 200`           |
| `float` | decimal number                 | `cm = 12.5`             |
| `bool`  | `True` / `False`               | `wall = False`          |
| `str`   | text                           | `name = "left"`         |
| `list`  | changeable sequence            | `pins = [26, 27, 28]`   |
| `tuple` | fixed sequence                 | `pos = (0, 0)`          |
| `dict`  | key to value                   | `dist = {"front": 20}`  |

Constants: by convention UPPER_CASE names. Python does not enforce it.

```python
LEFT_MOTOR_PIN = 15
```

## 3. Pins

```python
from machine import Pin, ADC, PWM

out = Pin(15, Pin.OUT)
out.value(1)                         # 1 = 3.3 V, 0 = 0 V (also .on() / .off())

btn = Pin(14, Pin.IN, Pin.PULL_UP)
v = btn.value()                      # 1 or 0

pot = ADC(Pin(26))                   # analog only on GP26, GP27, GP28
a = pot.read_u16()                   # 0..65535 (0..3.3 V)

pwm = PWM(Pin(16))
pwm.freq(1000)                       # 1 kHz
pwm.duty_u16(32768)                  # 0..65535, here 50 %
```

`Pin.PULL_UP` turns on an internal resistor, so a button wired between the pin and GND
reads `1` when released and `0` when pressed.

The Pico is a 3.3 V board. Its pins are not 5 V tolerant: never put 5 V on a GPIO.

## 4. Operators

```python
+  -  *  /  //  %  **     # math: / always gives float, // drops decimals, ** is power
==  !=  <  >  <=  >=      # comparison
and  or  not              # logic (words, not symbols)
x += 5                    # shortcut, there is no x++
```

`7 / 2` is `3.5`. `7 // 2` is `3`.

## 5. Decisions and loops

```python
if distance < 10:
    stop_motors()
elif distance < 30:
    turn()
else:
    forward()

for i in range(5):            # i = 0, 1, 2, 3, 4
    blink()

while btn.value() == 1:       # wait until pressed
    pass
```

`pass` means "do nothing", needed because a block cannot be empty.

## 6. Functions

```python
def forward(speed):
    left.duty_u16(speed)
    right.duty_u16(speed)

def add(a, b):
    return a + b
```

A function without `return` returns `None`.

## 7. print (your debugger)

```python
print("distance:", 42)
```

The output shows in Thonny's shell or in `mpremote repl`. No baud rate to set.
When something does not work, print the values. This solves most problems.

Errors print a traceback. Read the last line first (the error type), then the line
number above it.

## 8. Time without freezing: `ticks_ms()`

`time.sleep()` stops everything. To keep reading sensors while waiting:

```python
import time

last = time.ticks_ms()

while True:
    now = time.ticks_ms()
    if time.ticks_diff(now, last) >= 500:   # every 500 ms
        last = now
        # do the periodic thing here
    # the rest of the code keeps running
```

Always use `time.ticks_diff()`, not `now - last`. The tick counter wraps around and
`ticks_diff` handles that.

## 9. Lists

```python
sensors = [ADC(Pin(26)), ADC(Pin(27)), ADC(Pin(28))]
for s in sensors:
    print(s.read_u16())

print(sensors[0].read_u16())   # indexes start at 0
```

Going past the end raises `IndexError` instead of corrupting memory.

## 10. Ultrasonic sensor (HC-SR04), common for mazes

The classic HC-SR04 runs on 5 V and its ECHO pin outputs 5 V. Put a voltage divider
(for example 1 kΩ from ECHO to the GPIO, 2 kΩ from the GPIO to GND) between ECHO and
the Pico, or use a 3.3 V version of the sensor.

```python
from machine import Pin, time_pulse_us
import time

trig = Pin(17, Pin.OUT)
echo = Pin(18, Pin.IN)

def read_cm():
    trig.off()
    time.sleep_us(2)
    trig.on()
    time.sleep_us(10)
    trig.off()
    us = time_pulse_us(echo, 1, 30000)   # 30 ms timeout
    if us < 0:                           # -1 or -2 means timeout, no echo
        return 0
    return us * 0.0343 / 2

while True:
    print(read_cm())
    time.sleep_ms(100)
```

## 11. Wall-avoiding robot skeleton

```python
from machine import Pin, PWM
import time

# Motor driver pins (e.g. L298N or TB6612). Adjust to your wiring.
MAX = 65535
l_fwd, l_back = PWM(Pin(10)), PWM(Pin(11))
r_fwd, r_back = PWM(Pin(12)), PWM(Pin(13))
for m in (l_fwd, l_back, r_fwd, r_back):
    m.freq(1000)

def drive(l, r):                 # -MAX..MAX each side
    l_fwd.duty_u16(l if l > 0 else 0)
    l_back.duty_u16(-l if l < 0 else 0)
    r_fwd.duty_u16(r if r > 0 else 0)
    r_back.duty_u16(-r if r < 0 else 0)

while True:
    d = read_cm()                # from section 10
    if 0 < d < 15:
        drive(-40000, 40000)     # wall ahead: spin in place
        time.sleep_ms(300)
    else:
        drive(45000, 45000)      # clear: go straight
```

Motors never connect directly to Pico pins. Always use a driver board and a separate
battery, with the grounds joined.

## Common mistakes

- Mixing tabs and spaces, or a wrong indent. Use 4 spaces everywhere.
- Forgetting `:` at the end of `if`, `for`, `while`, `def`.
- `=` instead of `==` inside `if` (Python gives a `SyntaxError`, read it).
- Using physical pin numbers instead of GP numbers.
- `now - last` instead of `time.ticks_diff(now, last)`.
- 5 V on a Pico pin (HC-SR04 ECHO without a divider).
- Saving the file as `blink.py` and expecting it to run at power-on. Only `main.py` does.
- A `main.py` with an infinite loop and no way out: press `Ctrl+C` in the REPL first.
- No shared GND between the Pico and the motor battery.

## Where to go next

- MicroPython docs, quick reference for the Pico:
  https://docs.micropython.org/en/latest/rp2/quickref.html
- ESP32 quick reference: https://docs.micropython.org/en/latest/esp32/quickref.html
- Not tested on hardware: the code above was written against the docs, not run on a board.
  Pin numbers are examples. Check them against your wiring.
