# Martian Colony

Martian Colony is a single-player desktop clicker and colony-management prototype built with Python and Pygame. Mine materials by clicking the Martian surface, then use those materials to build a colony that can support its population.

## Gameplay

- Mine materials manually and follow two introductory objectives that lead to your first solar panel.
- Use the shop to place five types of buildings on a tile grid. Prices rise as you construct more buildings of the same type, and some buildings require earlier construction.
- Produce energy with solar panels, food with greenhouses, water with extractors, and materials with factories. Habitats grow the population. The colony consumes food and water over time, and prolonged shortages can end the run.
- Upgrade production buildings and resume your colony from a single local save.
- After the first building is placed, timed events can change production, leave materials on the surface, or offer a choice. Each event shows its effect and the time remaining.

## Screenshots and demo

| Place a building | Upgrade production |
| --- | --- |
| ![A highlighted tile ready for the first solar panel](docs/assets/building-placement.png) | ![The solar panel upgrade dialog showing level two and the next cost](docs/assets/building-upgrade.png) |
| **Run a colony** | **Resume a save** |
| ![All five building types placed on the Martian surface](docs/assets/colony-production.png) | ![The main menu offering Continue and New Game after saving](docs/assets/resume-colony.png) |

[Watch the 49-second gameplay video with original game audio](docs/assets/gameplay.mp4)

The demo follows a colony from manual mining and a solar panel upgrade to seven buildings, all five random events, and saving and continuing from the main menu. Events were cued in sequence for the recording.

![Gameplay GIF showing mining, construction, upgrades, events, and saving](docs/assets/gameplay.gif)

### Random events

| Dust storm | Solar flare | Meteorite |
| --- | --- | --- |
| ![Pixel-art dust gusts sweeping across the colony](docs/assets/dust-storm.png) | ![Electric arcs around a solar panel during a flare](docs/assets/solar-surge.png) | ![A fallen meteorite marked with a glowing arrow](docs/assets/meteor-cache.png) |

| Factory failure | Orbital cargo |
| --- | --- |
| ![Smoke and sparks over a damaged factory with repair and wait buttons](docs/assets/factory-failure.png) | ![A landed cargo capsule with material and provisions choices](docs/assets/orbital-cargo.png) |

- **Dust storm** reduces all building output by 35%. **Solar flare** boosts solar panel output by 60%. Click a **meteorite** to collect 12 materials before it expires.
- **Factory failure** stops one factory for up to 15 seconds. Pay 12 materials to restore it immediately, or wait. A stopped factory uses no energy or water.
- **Orbital cargo** can land on an empty tile. Click the capsule and choose either 16 materials or 10 food and 10 water before the 18-second timer expires.

## Install and run

Use Python 3.12 and a graphical desktop. The application has been verified on Linux with Python 3.12 and Pygame 2.6.1.

Run these commands from the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

On Windows PowerShell, use `py -3.12 -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then run `.venv\Scripts\python.exe main.py`.

The game loads its assets and writes `save.json` relative to the repository root. It runs offline and requires no accounts, environment variables, or external services. Music and button sounds play when an audio device is available.

## Controls

| Action | Input |
| --- | --- |
| Gather materials | Left-click empty ground |
| Construct a building | Left-click a shop item, then a free tile |
| Cancel placement | Right-click or press Esc |
| Inspect or upgrade | Left-click a placed building |
| Save and return to the menu | Click the exit icon beside the shop |
| Save and quit | Close the game window |

Continue loads the local save. New Game starts a fresh colony. The next successful save replaces the previous colony.

## Stack and architecture

Python owns the simulation and JSON persistence. Pygame handles the desktop window, mouse input, sprite rendering, and audio through SDL. `balance.json` defines starting resources, shop prices, prerequisites, production, and upgrade costs.

```mermaid
flowchart LR
    Main["main.py · Pygame loop"] --> Menu["ui/menu.py · Main menu"]
    Main --> Game["game.py · Colony simulation and input"]
    Balance["balance.json · Economy rules"] --> Game
    Game --> Shop["ui/shop.py · Shop and prices"]
    Game --> Core["core/ · Resources and run state"]
    Game --> World["worlds/ · Tile grid and buildings"]
    Game --> Goals["Quests and on-screen notifications"]
    Game --> Events["event_manager.py · Timed events and overlays"]
    Game --> Save["core/save_manager.py"]
    Save <--> File["Local save.json"]
```

## Known limitations

- In-game text is in Russian. The window fits smaller desktops by scaling the original layout, so text can become harder to read on compact screens.
- There is one local save slot. Progress is saved when leaving the game or closing the window. An interrupted process can lose progress since the last save.
- Progression includes two tutorial objectives and open-ended survival. Active events are session-only and the event timer starts over when you resume a save.
- The repository provides a source launch. Packaged builds and Windows and macOS runtime behavior have not been verified.

## Next steps

- Playtest the economy through longer runs and show production and consumption rates in the interface.
- Add more progression objectives and event interactions, such as building an antenna and keeping it powered through a storm.
- Add localized strings and a UI scale setting for smaller screens.
- Add automated smoke coverage for the desktop loop and verify packaging on each supported desktop platform.
