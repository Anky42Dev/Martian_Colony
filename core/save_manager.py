import json
import math
import tempfile
from pathlib import Path


class SaveManager:
    def __init__(self, balance, grid, filename="save.json"):
        self.path = Path(filename)
        self.balance = balance
        self.grid = grid

    def load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not self._valid(data):
                raise ValueError("unexpected save data")
            return data
        except FileNotFoundError:
            return None
        except (OSError, ValueError, OverflowError) as error:
            print("Ошибка загрузки сохранения:", error)
            return None

    def _valid(self, data):
        if not isinstance(data, dict):
            return False
        resources = data.get("resources")
        buildings = data.get("buildings")
        state = data.get("state", {})
        if not isinstance(resources, dict) or not isinstance(buildings, list) or not isinstance(state, dict):
            return False
        if any(type(value) not in (int, float) or not math.isfinite(value) for value in resources.values()):
            return False

        occupied = set()
        for building in buildings:
            if not isinstance(building, dict) or not isinstance(building.get("type"), str):
                return False
            if building["type"] not in self.balance["buildings"]:
                return False
            x, y, level = building.get("grid_x"), building.get("grid_y"), building.get("level", 1)
            if type(x) is not int or type(y) is not int or type(level) is not int or level < 1:
                return False
            if not (0 <= x < self.grid.cols and 0 <= y < self.grid.rows) or (x, y) in occupied:
                return False
            occupied.add((x, y))
        return True

    def save(self, data):
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.path.parent,
                prefix=f".{self.path.name}.", suffix=".tmp", delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)
                json.dump(data, temp_file, indent=2, ensure_ascii=False, allow_nan=False)
            temp_path.replace(self.path)
            return True
        except (OSError, ValueError) as error:
            print("Ошибка сохранения:", error)
            return False
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
