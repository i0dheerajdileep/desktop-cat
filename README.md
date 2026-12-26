# Desktop Cat

A small pixel cat that lives on your Windows desktop. It walks along the tops of your windows, climbs the sides of the screen, peeks in from the edges and knocks cups over.

**[Get it from the website](https://i0dheerajdileep.github.io/desktop-cat/)** or from the [latest release](https://github.com/i0dheerajdileep/desktop-cat/releases/latest).

## Touching it

- Click: it runs away
- Drag: pick it up or throw it
- Stroke it with the mouse, without clicking: it purrs
- Right-click: feed it, pick a trick, turn on quiet mode or quit

## Running the code

You need Windows and Python 3. There are no other dependencies.

    python pet.py

To build the app yourself:

    pip install pyinstaller
    pyinstaller --onefile --windowed --name DesktopCat --icon cat.ico pet.py

## Privacy

The cat reads window positions and the mouse position. It doesn't take screenshots, record typing, open your files or use the internet. It moves your cursor only if you turn that on in its menu.
