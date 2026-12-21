# Martian Colony

A single-player desktop clicker about building a colony on Mars. Mine materials by clicking the surface, turn them into buildings, and keep the colony supplied as its population grows.

![A working colony with solar panels, a greenhouse, a water extractor, a factory, and a habitat](docs/assets/colony-production.png)

**[Watch the 49-second gameplay video with game audio](docs/assets/gameplay.mp4)** · [Open the 39-second GIF](docs/assets/gameplay.gif) · [Install and run](#install-and-run)

The demo follows a new colony through mining, construction, a solar panel upgrade, five timed events, and saving and continuing. The events were cued in sequence for the recording.

## Gameplay

- **Mine and build.** Two tutorial objectives guide you to your first solar panel. Buy buildings from the shop and place them on free tiles. Each additional building of the same type costs more.
- **Manage production.** Solar panels generate energy, greenhouses grow food, extractors pump water, factories produce materials, and habitats grow the population. A sustained food or water shortage can end the run.
- **Upgrade and continue.** Upgrade production buildings and resume a colony from a local save.

| Place a building | Upgrade a solar panel | Continue a saved colony |
| --- | --- | --- |
| ![A highlighted tile ready for the first solar panel](docs/assets/building-placement.png) | ![The solar panel upgrade dialog showing level two and the next cost](docs/assets/building-upgrade.png) | ![The menu showing Continue and New Game](docs/assets/resume-colony.png) |

### Timed events

The event clock starts after the first building is placed. A banner shows the effect and time remaining.

| Event | Effect or decision |
| --- | --- |
| [Dust storm](docs/assets/dust-storm.png) | All building output drops by 35% for 10 seconds. |
| [Solar flare](docs/assets/solar-surge.png) | Solar panels generate 60% more energy for 8 seconds. |
| [Meteorite](docs/assets/meteor-cache.png) | Click the fragment to collect 12 materials before it expires. |
| [Factory failure](docs/assets/factory-failure.png) | Pay 12 materials to restore one factory immediately, or let it idle for up to 15 seconds. An idle factory uses no energy or water. |
| [Orbital cargo](docs/assets/orbital-cargo.png) | Click the capsule within 18 seconds and choose 16 materials or 10 food and 10 water. |

| Repair a damaged factory | Choose supplies from a cargo capsule |
| --- | --- |
| ![A damaged factory with repair and wait options](docs/assets/factory-failure.png) | ![A cargo capsule with material and provisions options](docs/assets/orbital-cargo.png) |

## Install and run

The game requires Python 3.12 and a graphical desktop. Pygame 2.6.1 is pinned in `requirements.txt`.

```bash
git clone --branch portfolio-improvements https://github.com/Anky42Dev/Martian_Colony.git
cd Martian_Colony
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

On Windows PowerShell, create the environment with `py -3.12 -m venv .venv`. Use `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe main.py` from the repository root.

Run the game from the repository root so it can find its assets and write `save.json`. The game runs offline without an account. Music and button sounds play when an audio device is available.

### Controls

| Action | Input |
| --- | --- |
| Mine materials | Left-click empty ground |
| Construct a building | Left-click a shop item, then a free tile |
| Cancel placement | Right-click or press Esc |
| Inspect or upgrade a building | Left-click a placed building |
| Collect a meteorite or open cargo | Left-click the object on the grid |
| Save and return to the menu | Click the exit icon beside the shop |
| Save and quit | Close the game window |

**Continue** restores the saved colony. **New Game** starts a fresh one, and the next successful save replaces the previous colony.

## Stack and architecture

Python runs the colony simulation and JSON persistence. Pygame and SDL handle input, rendering, and audio. `balance.json` defines starting resources, shop prices, prerequisites, production, and upgrade costs.

```mermaid
flowchart LR
    Main["main.py · Desktop event loop"] --> Menu["ui/menu.py · Main menu"]
    Main --> Game["game.py · Simulation and input"]
    Balance["balance.json · Economy rules"] --> Game
    Game --> Shop["ui/shop.py · Shop and prices"]
    Game --> World["worlds/ · Tile grid and buildings"]
    Game --> Core["core/ · Resources and run state"]
    Game --> Events["event_manager.py · Timed events"]
    Game --> Quest["quest_manager.py · Tutorial objectives"]
    Game --> Save["core/save_manager.py · Persistence"]
    Save <--> File["Local save.json"]
```

## Verification and limitations

- Verified on Linux with Python 3.12 and Pygame 2.6.1. Playthroughs covered construction, upgrades, all five timed events, both cargo rewards, and restarting from a saved colony.
- Closing and relaunching the application restored building type, position, upgrade level, resources, and tutorial state. A corrupt save was rejected, and a simulated write failure preserved the previous save.
- The game has one save slot. It saves on return to the menu or window close. The current event and countdown reset on Continue.
- The main menu is in English and most in-game text is in Russian. The original layout scales down on smaller desktops, which can make text harder to read.
- Windows and macOS runtime behavior and packaged builds remain unverified.

## Next steps

- Show production and consumption rates and playtest the economy across longer runs.
- Add progression beyond the tutorial, such as building an antenna and keeping it powered through a storm.
- Add localization, adjustable UI scaling, and automated desktop smoke tests.
