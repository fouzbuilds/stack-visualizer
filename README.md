# Stack Visualizer

A GUI stack visualizer made with Python (Tkinter) for my Data Structures lab (CS-511, Lab 05). It shows how a stack actually works — push, pop, peek and the LIFO order — with animations, so every operation is easy to follow.

![Stack Visualizer](screenshot.png)

## Quick Start

```
python "Stack Visualizer.py"
```

That's it — one command. No extra libraries are needed, only Python 3 with Tkinter.

Note for Linux users: Tkinter is a separate package on some distros.

- Arch: `sudo pacman -S tk`
- Ubuntu / Debian: `sudo apt install python3-tk`

On Windows and macOS it comes with the normal Python installer.

## Features

- Liquid glassmorphism UI — frosted glass panels, a flowing aurora background with rising bubbles, and soft spring animations when elements land
- Push, Pop, Peek, Search, Display and Size
- Bulk Push (comma separated values, e.g. `10,25,7,42,18`) and Random Data
- Edit or insert at any index, Reverse, Swap Top 2
- Auto Demo mode that keeps pushing and popping on its own
- Live stats: stack size, top element, push / pop count and peak size
- Operation history with timestamps, plus a small live graph of the stack size
- Capacity bar (max 9 elements) with overflow and underflow messages
- 3 themes: Cyber, Matrix and Sunset
- Animation speed control
- Each operation also shows its time complexity, e.g. Push is O(1)

## Concepts used

- Stack ADT and the LIFO principle
- Overflow and underflow conditions
- Time complexity of stack operations

---

Fouz Khan — BS Artificial Intelligence, University of Layyah
