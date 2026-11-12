"""光色格子：只在初始化或显式效果中刷新。"""
import random
from dataclasses import dataclass, field

COLORS = ("red", "blue", "green", "yellow")
RAINBOW = "rainbow"
COLOR_NAMES = dict(zip((*COLORS, RAINBOW), ("红", "蓝", "绿", "黄", "彩")))
ROWS, COLUMNS = 4, 5


@dataclass
class LightBoard:
    tiles: list = field(default_factory=list)
    rng: random.Random = field(default_factory=random.Random, repr=False)

    def __post_init__(self):
        if not self.tiles:
            self.refresh_tiles()
        if len(self.tiles) != ROWS or any(len(row) != COLUMNS for row in self.tiles):
            raise ValueError("光色格子必须为 4 行 5 列。")
        if any(color not in COLOR_NAMES for row in self.tiles for color in row):
            raise ValueError("未知光色。")

    def count(self, color):
        if color not in COLOR_NAMES:
            raise ValueError(f"未知光色：{color}")
        return sum(tile == color or (color != RAINBOW and tile == RAINBOW)
                   for row in self.tiles for tile in row)

    def set_tile(self, row, column, color):
        if color not in COLOR_NAMES or not (0 <= row < ROWS and 0 <= column < COLUMNS):
            raise ValueError("格子坐标或光色无效。")
        self.tiles[row][column] = color

    def convert_tiles(self, source_color, target_color):
        if source_color not in COLOR_NAMES or target_color not in COLOR_NAMES:
            raise ValueError("未知光色。")
        for row in self.tiles:
            for index, color in enumerate(row):
                if color == source_color:
                    row[index] = target_color

    def refresh_tiles(self):
        # 随机刷新绝不生成彩色；回合切换不调用此方法。
        self.tiles = [[self.rng.choice(COLORS) for _ in range(COLUMNS)] for _ in range(ROWS)]
