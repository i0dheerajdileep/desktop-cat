# Desktop Cat

A small pixel cat that lives on your Windows desktop. It walks along the tops of your windows, climbs the sides of the screen, peeks in from the edges and knocks cups over.

**[Get it from the website](https://i0dheerajdileep.github.io/desktop-cat/)** or from the [latest release](https://github.com/i0dheerajdileep/desktop-cat/releases/latest).

## Touching it

- Click: it runs away
- Drag: pick it up or throw it
- Stroke it with the mouse, without clicking: it purrs
- Right-click: feed it, pick a trick, turn on quiet mode or quit

## Reminders

- Water: about every 60 minutes of use. Click the glass when you've had a drink. If you miss it, the cat tries once more after 30 minutes.
- Breaks: after 50 minutes at the screen. Stepping away for 5 minutes resets the timer.
- Check-ins: at most every 2 hours, plus a bedtime nudge after 11 PM.

Reminders are at least 20 minutes apart, wait up to 10 minutes for a pause in your typing, and are held during full-screen apps, quiet mode and "Focus for 1 hour". Change or turn them off in the right-click menu under Reminders.

## Running the code

You need Windows and Python 3. There are no other dependencies.

    python pet.py

To build the app yourself:

    pip install pyinstaller
    pyinstaller --onefile --windowed --name DesktopCat --icon cat.ico pet.py

## Privacy

The cat reads window positions, the mouse position and how long ago you last used the mouse or keyboard. It doesn't take screenshots, record typing, open your documents or use the internet. Settings and today's totals are saved in `%APPDATA%\DesktopCat\settings.json`. It moves your cursor only if you turn that on in its menu.
