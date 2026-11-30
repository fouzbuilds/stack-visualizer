# Stack Visualizer

A GUI stack visualizer made with Python (Tkinter) for my Data Structures lab (CS-511, Lab 05). It shows how a stack actually works — push, pop, peek and the LIFO order — with animations, so every operation is easy to follow.

![Stack Visualizer](screenshot.png)

## Quick Start (Windows)

1. Install Python 3 from [python.org](https://www.python.org/downloads/) — on the first setup screen, tick **Add Python to PATH** and finish the install. Tkinter comes built in with Python on Windows, so nothing else needs to be installed.
2. Download this project: click the green **Code** button above, then **Download ZIP**, and extract the folder.
3. Open the extracted folder, click the address bar in File Explorer, type `cmd` and press Enter. In the Command Prompt that opens, run:

```
python "Stack Visualizer.py"
```

The visualizer window opens — that's all. (Double-clicking `Stack Visualizer.py` also works.)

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
