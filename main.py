import asyncio
from dataclasses import dataclass
from functools import lru_cache

import pygame


SCREEN_WIDTH = 390
SCREEN_HEIGHT = 844
GAME_HEIGHT = 371
FPS = 60
GROUND_Y = 296
GOAL_WIDTH = 24
GOAL_HEIGHT = 108
PLAYER_SPEED = 3.2
GRAVITY = 0.62
JUMP_SPEED = -12.4
MAX_ACTION_AMOUNT = 5
ADJUSTABLE_ACTIONS = ("left", "right", "jump")

def pits(*positions):
    return tuple(pygame.Rect(x, GROUND_Y, width, 100) for x, width in positions)


def obstacles(*blocks):
    return tuple(
        pygame.Rect(x, GROUND_Y - height, width, height)
        for x, width, height in blocks
    )


def get_pen_rect(stage, camera_x=0):
    return pygame.Rect(
        PEN_POSITIONS[stage] - 8 - camera_x,
        GROUND_Y - PEN_HEIGHTS.get(stage, 42),
        16,
        25,
    )


# 幅、ゴール、穴、壁、敵。各面で教えたい操作がコースの中心になるようにする。
STAGE_DATA = {
    1: (980, 900, (), (), ()),                         # 右移動
    2: (1100, 960, ((340, 60),), (), ()),               # ジャンプ
    3: (1500, 1410, (), (), ()),                        # 左移動と左のペン
    4: (1700, 1560, (), (), (500, 1100)),               # 攻撃
    5: (2050, 1940, ((620, 150),), (), ()),             # 数字を変える大ジャンプ
    6: (1700, 1560, (), (), tuple(range(500, 1301, 100))),  # 敵を一列に。同じボタンに移動+攻撃
    7: (2000, 1880, ((500, 56), (900, 56), (1300, 56), (1650, 56)), (), ()),  # もし穴が前にあるならジャンプ
    8: (2000, 1880, (), (), (500, 800, 1100, 1400, 1700)),  # もし敵が前にいるならこうげき
    9: (2200, 2070, ((460, 160), (1370, 220)), ((850, 76, 64), (1800, 76, 76)), (620, 1200, 1940)),
    10: (2400, 2260, ((360, 160), (760, 240), (1440, 260)), ((600, 76, 72), (1190, 80, 84), (1880, 84, 92)), (520, 1080, 1780, 2100)),
    11: (2050, 1940, (), (), ()),                       # 自由制作
}
STAGE_WIDTHS = {stage: data[0] for stage, data in STAGE_DATA.items()}
STAGE_GOALS = {stage: data[1] for stage, data in STAGE_DATA.items()}
STAGE_PITS = {stage: pits(*data[2]) for stage, data in STAGE_DATA.items()}
STAGE_OBSTACLES = {stage: obstacles(*data[3]) for stage, data in STAGE_DATA.items()}
STAGE_ENEMIES = {stage: data[4] for stage, data in STAGE_DATA.items()}

PEN_HEIGHTS = {1: 72}
EXTRA_STAGE = 11
GOAL_REQUIREMENTS = {
    1: (), 2: ("gap_crossed",), 3: ("stage3_moved_left", "stage3_pen_collected"),
    4: ("enemies",), 5: ("gap_crossed", "large_jump_used"),
    6: ("enemies", "combined_action_used"),
    7: ("gap_crossed", "auto_jump_used"),
    8: ("enemies", "auto_attack_used"),
    9: ("enemies", "gap_crossed"),
    10: ("all_enemies", "gap_crossed"), EXTRA_STAGE: ("all_enemies",),
}
PEN_POSITIONS = dict(enumerate((370, 540, 180, 800, 1220, 1180, 1250, 1250, 1680, 1390), 1))

INPUTS = ("left", "right", "circle", "cross", "triangle", "square")
CONTROL_ORDER = ("left", "circle", "cross", "triangle", "square", "right")
EVENTS = INPUTS
# 「もし☐☐なら○○する」の☐☐
CONDITIONS = ("pen_got", "enemy_defeated", "enemy_ahead", "pit_ahead")
ACTIONS = (
    "left",
    "right",
    "jump",
    "attack",
)
EVENT_LABELS_JA = {
    "left": "←",
    "circle": "○",
    "cross": "×",
    "triangle": "△",
    "square": "□",
    "right": "→",
    "pen_got": "ペンを入手",
    "enemy_defeated": "敵を倒した",
    "enemy_ahead": "敵が前にいる",
    "pit_ahead": "穴が前にある",
}
ACTION_LABELS_JA = {
    "left": "左に",
    "right": "右に",
    "jump": "ジャンプ",
    "attack": "こうげき",
}
PALETTE_CATEGORIES = ("event", "cond", "action")
STAGE3_LOCATIONS = {
    "left_1": 350,
    "left_2": 620,
    "center_1": 890,
    "center_2": 1160,
    "right_1": 1430,
    "right_2": 1700,
}
STAGE3_ELEMENT_TYPES = ("pit", "enemy", "obstacle")
STAGE3_ELEMENT_LABELS_JA = {
    "pit": "穴",
    "enemy": "敵",
    "obstacle": "障害物",
}
STAGE3_LOCATION_LABELS_JA = {
    "left_1": "左1",
    "left_2": "左2",
    "center_1": "中央1",
    "center_2": "中央2",
    "right_1": "右1",
    "right_2": "右2",
}
EVENT_PALETTE = tuple(
    (button, EVENT_LABELS_JA[button]) for button in CONTROL_ORDER
)
CONDITION_PALETTE = tuple((c, EVENT_LABELS_JA[c]) for c in CONDITIONS)
PALETTE_BLOCKS_JA = (
    ("left", "左に動く"),
    ("right", "右に動く"),
    ("jump", "ジャンプする"),
    ("attack", "こうげきする"),
)
ACTION_VERBS_JA = {
    "left": "動く",
    "right": "動く",
    "jump": "の高さ",
    "attack": "する",
}

TUTORIAL_TARGETS = (
    ("rule_trigger", 0),
    ("rule_action", 0),
    ("run", None),
    ("control", "right"),
    ("palette_mode", None),
    ("palette_event", "circle"),
    ("palette_action", "jump"),
    ("run", None),
    ("control", "right+circle"),
    ("control", "right"),
    ("stage2", None),
    ("palette_mode", None),
    ("palette_event", "left"),
    ("palette_action", "left"),
    ("run", None),
    ("control", "left"),
    (None, None),
    ("control", "right"),
    ("palette_mode", None),
    ("palette_event", "cross"),
    ("palette_action", "attack"),
    ("run", None),
    ("control", "cross"),
    ("control", "right"),
    ("control", "cross"),
    ("control", "right"),
    (None, None),
)
TUTORIAL_TEXT_JA = (
    ("まずは右に進もう", "1つめの左の欄をタップして「→」にしよう。", "右を押したら「右に動く」よ"),
    ("動きを選ぼう", "下の欄もタップして「→を押すと右に動く」にしよう。", "上の「実行」を押してみよう"),
    ("ルールができた", "上の「実行」をタップしよう。", "右のボタンで進もう"),
    ("まずは右に進もう", "画面の「→」を押し続けてゴールを目指そう。", "右へ進もう"),
    ("穴の前まで来たね", "上の「ブロック一覧」をタップしよう。", "イベントからジャンプを選ぼう"),
    ("ジャンプのボタンを選ぼう", "イベントの「○」ブロックを選ぼう。", "次は動きを選ぼう"),
    ("ジャンプの動きを選ぼう", "動きの「ジャンプする」ブロックを選ぼう。", "上の「実行」を押してね"),
    ("ジャンプのルールができた", "上の「実行」をタップしよう。", "「→」と「○」をいっしょに押そう"),
    ("穴をこえてみよう", "「→」と「○」をいっしょに押してね。", "向こう岸に着くまで押し続けよう"),
    ("穴をこえたよ", "右へ進んでゴールを目指そう。", "ゴールに着いたら1面クリア"),
    ("ステージクリア", "ゴールに着いたね。", "次のステージへ進もう"),
    ("左へ進むルールを作ろう", "上の「ブロック一覧」をタップしよう。", "イベントから「←」を選ぼう"),
    ("左のイベントを選ぼう", "イベントの「←」ブロックを選ぼう。", "次は動きを選ぼう"),
    ("左へ動く設定を作ろう", "動きの「左に動く」ブロックを選ぼう。", "左移動のルールができるよ"),
    ("ルールを実行しよう", "上の「実行」をタップしよう。", "左のボタンで動けるよ"),
    ("左へ進もう", "「←」を押して左のペンを取ろう。", "穴は○でジャンプして越えよう"),
    ("ペンを取ったら右へ", "ペンを取って右のゴールへ行こう。", "穴は○でジャンプして越えよう"),
    ("ステージ4へようこそ", "右へ進んで敵の近くまで行こう。", "敵の近くでこうげき"),
    ("こうげきルールを作ろう", "上の「ブロック一覧」をタップしよう。", "イベントからこうげきを選ぼう"),
    ("こうげきボタンを選ぼう", "イベントの「×」ブロックを選ぼう。", "次は動きを選ぼう"),
    ("こうげきの動きを選ぼう", "動きの「こうげきする」ブロックを選ぼう。", "上の「実行」を押してね"),
    ("こうげきルールができた", "上の「実行」をタップしよう。", "敵の近くで「×」を押そう"),
    ("敵をたおそう", "敵の近くで「×」を押してね。", "1体たおしたら次の敵へ"),
    ("1体たおしたね", "右へ進んで次の敵を探そう。", "敵の近くで「×」"),
    ("次の敵が見つかった", "敵の近くで「×」を押そう。", "ぜんぶたおしてゴールへ"),
    ("敵をぜんぶたおした", "右へ進んでゴールを目指そう。", "ゴールに着いたら3面クリア"),
    ("ステージ4クリア", "敵をたおしてゴールできたね。", "チュートリアルはおしまい"),
)
# 5〜8面のステップ式チュートリアル。 (対象, 値, タイトル, 説明)
# 説明の {n}/{m} は「たおした敵 / 敵の数」に置き換わる
TUTORIAL_IDLE = len(TUTORIAL_TARGETS) - 1
_NEW_TUTORIALS = {
    5: (
        ("run", None, "実行しよう", "「実行」をタップしてスタートしよう。"),
        ("control", "right", "大きな穴だ！", "「→」を押して、穴の手前まで進もう。"),
        ("jump_amount", None, "ジャンプを強くしよう", "ジャンプの数字をタップして5にしよう。"),
        ("run", None, "ルールを変えたよ", "もう一度「実行」をタップしよう。"),
        ("control", "right+circle", "大ジャンプ！", "「→」と「○」をいっしょに押して穴を越えよう。"),
        ("control", "right", "穴をこえたよ", "「→」を押してゴールを目指そう。"),
    ),
    6: (
        ("run", None, "実行しよう", "「実行」をタップしてスタートしよう。"),
        ("control", "right", "敵がたくさん！", "「→」を押して、敵の近くまで進もう。"),
        ("palette_mode", None, "ひとつのボタンに2つ", "「ブロック一覧」をタップしよう。"),
        ("palette_event", "right", "「→」を選ぼう", "同じ「→」に、もう1つ動きを足すよ。"),
        ("palette_action", "attack", "こうげきを選ぼう", "「→を押すとこうげき」を作ろう。"),
        ("run", None, "ルールができた", "「実行」をタップしよう。"),
        ("control", "right", "進みながらこうげき", "「→」を押し続けて敵をたおそう。{n}/{m}体"),
        ("control", "right", "ぜんぶたおした！", "「→」を押してゴールを目指そう。"),
    ),
    7: (
        ("palette_mode", None, "「もし」ブロック", "穴の前で自動ジャンプさせよう。「ブロック一覧」を押そう。"),
        ("palette_tab", "cond", "「もし」を選ぼう", "上の「もし」タブをタップしよう。"),
        ("palette_event", "pit_ahead", "条件を選ぼう", "「穴が前にある」ブロックを選ぼう。"),
        ("palette_action", "jump", "動きを選ぼう", "「ジャンプする」ブロックを選ぼう。"),
        ("run", None, "ルールができた", "「実行」をタップしよう。"),
        ("control", "right", "「→」で進もう", "「→」を押し続けよう。穴の前で自動ジャンプするよ。"),
        ("control", "right", "自動ジャンプ成功！", "「→」を押し続けてゴールへ進もう。"),
    ),
    8: (
        ("palette_mode", None, "もう1つの「もし」", "敵の前で自動こうげき！「ブロック一覧」を押そう。"),
        ("palette_tab", "cond", "「もし」を選ぼう", "上の「もし」タブをタップしよう。"),
        ("palette_event", "enemy_ahead", "条件を選ぼう", "「敵が前にいる」ブロックを選ぼう。"),
        ("palette_action", "attack", "動きを選ぼう", "「こうげきする」ブロックを選ぼう。"),
        ("run", None, "ルールができた", "「実行」をタップしよう。"),
        ("control", "right", "「→」で進もう", "「→」を押し続けよう。敵の前で自動こうげきするよ。"),
        ("control", "right", "自動こうげき成功！", "「→」を押し続けて全員たおそう。{n}/{m}体"),
    ),
}
STAGE_TUTORIAL_START = {}
STAGE_TUTORIAL_END = {}
_targets = list(TUTORIAL_TARGETS)
_texts = list(TUTORIAL_TEXT_JA)
for _stage, _steps in _NEW_TUTORIALS.items():
    STAGE_TUTORIAL_START[_stage] = len(_targets)
    for _field, _value, _title, _prompt in _steps:
        _targets.append((_field, _value))
        _texts.append((_title, _prompt, ""))
    STAGE_TUTORIAL_END[_stage] = len(_targets) - 1
TUTORIAL_TARGETS = tuple(_targets)
TUTORIAL_TEXT_JA = tuple(_texts)

# クリアしたときに出す、その面で学んだことのまとめ
WON_TEXT_JA = {
    5: ("大ジャンプ成功！", "数字を大きくすると、高く遠くへ跳べるよ。"),
    6: ("2つの動きができた！", "1つのボタンに、動きをいくつも入れられるよ。"),
    7: ("自動ジャンプ成功！", "「もし」を使うと、ボタン無しで動かせるよ。"),
    8: ("自動こうげき成功！", "「もし」で、敵の前で勝手にこうげきできたね。"),
    9: ("中級コースクリア！", "ブロックの組み合わせが上手だね。"),
    10: ("おうちに帰れたよ！", "次はエクストラで自由にステージを作ろう。"),
}
STAGE_CLEAR_LABELS_JA = (
    "ステージ1クリア",
    "ステージ2クリア",
    "ステージ3クリア",
    "ステージ4クリア",
    "ステージ5クリア",
    "ステージ6クリア",
    "ステージ7クリア",
    "ステージ8クリア",
    "ステージ9クリア",
    "10ステージクリア",
    "エクストラステージクリア",
)
PEN_FOUND_LABELS = {
    True: "ペン",
    False: "ペン",
}

FONT_PATH = "fonts/DotGothic16-Regular.ttf"


def choose_font(size):
    try:
        return pygame.font.Font(FONT_PATH, size), True
    except (FileNotFoundError, OSError):
        pass
    for name in ("meiryo", "yugothic", "notosanscjk", "msgothic"):
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size), True
    return pygame.font.Font(None, size + 4), False


class Player:
    def __init__(self):
        self.width = 32
        self.height = 32
        self.reset()

    def reset(self):
        self.x = 64.0
        self.y = float(GROUND_Y - self.height)
        self.vy = 0.0
        self.on_ground = True

    def update(self, horizontal_speed, obstacles, world_width, pits):
        start_center_x = self.x + self.width / 2
        self.x = max(0.0, min(self.x + horizontal_speed, world_width - self.width))
        player_rect = pygame.Rect(round(self.x), round(self.y), self.width, self.height)
        for obstacle in obstacles:
            obstacle_in_pit = any(
                pit.left < obstacle.centerx < pit.right for pit in pits
            )
            if obstacle_in_pit:
                continue
            if player_rect.colliderect(obstacle):
                if horizontal_speed > 0:
                    self.x = obstacle.left - self.width
                elif horizontal_speed < 0:
                    self.x = obstacle.right
                player_rect.x = round(self.x)

        previous_top = self.y
        previous_bottom = self.y + self.height
        self.vy += GRAVITY
        self.y += self.vy
        player_rect.y = round(self.y)
        self.on_ground = False

        if previous_bottom > GROUND_Y or self.y + self.height > GROUND_Y:
            for pit in pits:
                if pit.left < start_center_x < pit.right:
                    half = self.width / 2
                    self.x = max(
                        pit.left - half + 1,
                        min(self.x, pit.right - half - 1),
                    )
                    player_rect.x = round(self.x)
                    break

        for obstacle in obstacles:
            obstacle_in_pit = any(
                pit.left < obstacle.centerx < pit.right for pit in pits
            )
            if obstacle_in_pit:
                continue
            horizontal_overlap = (
                player_rect.left < obstacle.right
                and player_rect.right > obstacle.left
            )
            if not horizontal_overlap:
                continue

            if (
                self.vy > 0
                and previous_bottom <= obstacle.top
                and self.y + self.height >= obstacle.top
            ):
                self.y = float(obstacle.top - self.height)
                self.vy = 0.0
                self.on_ground = True
            elif (
                self.vy < 0
                and previous_top >= obstacle.bottom
                and self.y <= obstacle.bottom
            ):
                self.y = float(obstacle.bottom)
                self.vy = 0.0
            player_rect.y = round(self.y)

        player_center_x = self.x + self.width / 2
        in_pit = any(pit.left < player_center_x < pit.right for pit in pits)
        if self.y + self.height >= GROUND_Y and not in_pit:
            self.y = float(GROUND_Y - self.height)
            self.vy = 0.0
            self.on_ground = True


class Enemy:
    def __init__(self, x):
        self.x = float(x)
        self.home_x = float(x)
        self.direction = -1
        self.width = 30
        self.height = 32
        self.alive = True

    def update(self):
        self.x += self.direction * 0.8
        if abs(self.x - self.home_x) > 24:
            self.direction *= -1

    def reset(self):
        self.x = self.home_x
        self.direction = -1
        self.alive = True


@dataclass
class StageProgress:
    gap_crossed: bool = False
    stage3_moved_left: bool = False
    stage3_pen_collected: bool = False
    large_jump_used: bool = False
    auto_jump_used: bool = False
    auto_attack_used: bool = False
    combined_action_used: bool = False


class BlockGame:
    def __init__(self):
        self.player = Player()
        self.rules = [{"button": "left", "action": "left", "amount": 1}]
        self.running = False
        self.stage_clear_labels = STAGE_CLEAR_LABELS_JA
        self.won = False
        self.previous_pressed_buttons = set()
        self.attack_cooldown = 0
        self.stage = 1
        self.screen = "title"
        self.cleared_stages = set()
        self.pens_collected = set()
        self.stage_complete = False
        self.progress = StageProgress()
        self.rule_created_timer = 0
        self.rule_created_label = ""
        self.failure_notice_timer = 0
        self.failure_message = ""
        self.enemies = []
        self.facing_direction = 1
        self.tutorial_step = 0
        self.editor_mode = "script"
        self.palette_category = "event"
        self.selected_rule = 0
        self.stage3_elements = []
        self.selected_stage3_element = "pit"
        self.selected_stage3_location = "left_1"
        self.stage3_view = "motion"
        self.pending_event = None

    @property
    def world_width(self):
        return STAGE_WIDTHS[self.stage]

    @property
    def obstacles(self):
        obstacles = STAGE_OBSTACLES[self.stage]
        if self.stage == EXTRA_STAGE:
            obstacles += tuple(
                pygame.Rect(
                    STAGE3_LOCATIONS[location] - 29,
                    GROUND_Y - 42,
                    58,
                    42,
                )
                for element, location in self.stage3_elements
                if element == "obstacle"
            )
        return obstacles

    @property
    def pits(self):
        pits = STAGE_PITS[self.stage]
        if self.stage == EXTRA_STAGE:
            pits += tuple(
                pygame.Rect(STAGE3_LOCATIONS[location] - 35, GROUND_Y, 70, 100)
                for element, location in self.stage3_elements
                if element == "pit"
            )
        return pits

    @property
    def tutorial_target(self):
        return TUTORIAL_TARGETS[self.tutorial_step]

    @property
    def defeated_enemy_count(self):
        return sum(not enemy.alive for enemy in self.enemies)

    @property
    def all_enemies_defeated(self):
        return self.defeated_enemy_count == len(self.enemies)

    @property
    def goal_unlocked(self):
        if self.stage_complete:
            return True
        for requirement in GOAL_REQUIREMENTS[self.stage]:
            if requirement == "enemies":
                if not self.enemies or not self.all_enemies_defeated:
                    return False
            elif requirement == "all_enemies":
                if not self.all_enemies_defeated:
                    return False
            elif not getattr(self.progress, requirement):
                return False
        return True

    def stage_is_unlocked(self, stage):
        if stage == 1:
            return True
        if stage == EXTRA_STAGE:
            return 10 in self.cleared_stages
        return stage - 1 in self.cleared_stages

    def begin_stage(self, stage):
        if not 1 <= stage <= EXTRA_STAGE or not self.stage_is_unlocked(stage):
            return
        self.stage = stage
        self.screen = "game"
        self.running = False
        self.player.reset()
        if stage == 3:
            self.player.x = 280.0
        self.enemies = [Enemy(x) for x in STAGE_ENEMIES.get(stage, ())]
        self.won = False
        self.stage_complete = False
        self.progress = StageProgress()
        self.progress.stage3_pen_collected = stage == 3 and stage in self.pens_collected
        self.previous_pressed_buttons.clear()
        self.attack_cooldown = 0
        self.facing_direction = 1
        self.rule_created_timer = 0
        self.failure_notice_timer = 0
        self.tutorial_step = {1: 0, 2: 3, 3: 11, 4: 17}.get(
            stage, STAGE_TUTORIAL_START.get(stage, TUTORIAL_IDLE)
        )
        self.editor_mode = "script"
        self.palette_category = "event"
        self.pending_event = None
        self.stage3_view = "motion"
        if stage == 11:
            self.enemies = [
                Enemy(STAGE3_LOCATIONS[location] - 15)
                for element, location in self.stage3_elements
                if element == "enemy"
            ]

    def select_stage(self, stage):
        self.begin_stage(stage)

    def advance_tutorial(self):
        limit = STAGE_TUTORIAL_END.get(self.stage, TUTORIAL_IDLE)
        self.tutorial_step = min(self.tutorial_step + 1, limit)

    def start(self):
        if not self.rules:
            return
        self.running = True

    def stop(self):
        self.running = False

    def start_next_stage(self):
        next_stage = self.stage + 1
        if self.stage_complete and next_stage <= EXTRA_STAGE:
            self.begin_stage(next_stage)
            self.running = True
            if self.tutorial_target == ("run", None):
                self.advance_tutorial()  # すでに実行中なので「実行」ステップは飛ばす

    def place_stage3_element(self):
        if self.stage != EXTRA_STAGE:
            return
        element = self.selected_stage3_element
        location = self.selected_stage3_location
        self.stage3_elements = [
            placement
            for placement in self.stage3_elements
            if placement != (element, location)
        ]
        self.stage3_elements.append((element, location))
        if element == "enemy":
            x = STAGE3_LOCATIONS[location] - 15
            self.enemies = [
                enemy for enemy in self.enemies if enemy.home_x != x
            ]
            self.enemies.append(Enemy(x))
        self.running = False

    def event_is_active(self, event, pressed_buttons):
        if event in INPUTS:
            return event in pressed_buttons
        if event == "pen_got":
            return self.stage in self.pens_collected
        if event == "enemy_defeated":
            return any(not enemy.alive for enemy in self.enemies)
        if event == "enemy_ahead":
            d = self.facing_direction
            return any(
                enemy.alive and 0 < (enemy.x - self.player.x) * d <= 90
                for enemy in self.enemies
            )
        if event == "pit_ahead":
            if not self.player.on_ground:
                return False
            for pit in self.pits:
                if self.facing_direction > 0:
                    gap = pit.left - (self.player.x + self.player.width)
                else:
                    gap = self.player.x - pit.right
                if -16 < gap <= 36:
                    return True
            return False
        if event == "always":
            return True
        if event == "grounded":
            return self.player.on_ground
        if event == "airborne":
            return not self.player.on_ground
        if event == "enemy_near":
            return any(
                enemy.alive and abs(enemy.x - self.player.x) <= 140
                for enemy in self.enemies
            )
        if event == "goal_near":
            return abs(STAGE_GOALS[self.stage] - self.player.x) <= 140
        if event == "enemies_cleared":
            return bool(self.enemies) and self.all_enemies_defeated
        return False

    def attack_nearby_enemy(self):
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            return
        player_center_y = self.player.y + self.player.height / 2
        for enemy in self.enemies:
            enemy_center_y = GROUND_Y - enemy.height / 2
            in_attack_range = (
                enemy.x <= self.player.x
                and enemy.x + enemy.width >= self.player.x - 68
                if self.facing_direction < 0
                else self.player.x <= enemy.x <= self.player.x + 68
            )
            if (
                enemy.alive
                and in_attack_range
                and abs(enemy_center_y - player_center_y)
                <= (enemy.height + self.player.height) / 2
            ):
                enemy.alive = False
                self.attack_cooldown = 24
                break

    def respawn(self, message):
        self.player.reset()
        if self.stage == 3:
            self.player.x = 280.0
        self.facing_direction = 1
        self.attack_cooldown = 0
        for enemy in self.enemies:
            enemy.reset()
        self.failure_message = message
        self.failure_notice_timer = 120

    def update_stage_tutorial(self):
        start = STAGE_TUTORIAL_START.get(self.stage)
        if start is None:
            return
        rel = self.tutorial_step - start
        p = self.player
        if self.stage == 5:
            if rel == 1 and self.pits and p.x >= self.pits[0].left - 22:  # 穴のふちぎりぎりで止まる
                self.advance_tutorial()
                self.running = False
            elif rel == 4 and self.progress.gap_crossed:
                self.advance_tutorial()
        elif self.stage == 6:
            if rel == 1 and any(
                e.alive and 0 < e.x - p.x < 130 for e in self.enemies
            ):
                self.advance_tutorial()
                self.running = False
            elif rel == 6 and self.all_enemies_defeated:
                self.advance_tutorial()
        elif self.stage == 7:
            if rel == 5 and self.progress.auto_jump_used:
                self.advance_tutorial()
        elif self.stage == 8:
            if rel == 5 and self.progress.auto_attack_used:
                self.advance_tutorial()

    def update(self, pressed_buttons):
        self.rule_created_timer = max(0, self.rule_created_timer - 1)
        self.failure_notice_timer = max(0, self.failure_notice_timer - 1)
        if not self.running:
            self.previous_pressed_buttons = set(pressed_buttons)
            return
        newly_pressed_buttons = set(pressed_buttons) - self.previous_pressed_buttons
        self.previous_pressed_buttons = set(pressed_buttons)
        active_rules = [
            rule
            for rule in self.rules
            if self.event_is_active(rule["button"], pressed_buttons)
        ]
        actions = {rule["action"] for rule in active_rules}
        button_actions = {}
        for rule in active_rules:
            button_actions.setdefault(rule["button"], set()).add(rule["action"])
        combined_action_active = any(
            {"right", "attack"} <= acts for acts in button_actions.values()
        )
        action_amounts = {
            action: max(
                rule.get("amount", 1)
                for rule in active_rules
                if rule["action"] == action
            )
            for action in ADJUSTABLE_ACTIONS
            if action in actions
        }
        horizontal_speed = (
            action_amounts.get("right", 0) - action_amounts.get("left", 0)
        ) * PLAYER_SPEED
        if horizontal_speed:
            self.facing_direction = 1 if horizontal_speed > 0 else -1
        if self.stage == 3 and horizontal_speed < 0:
            self.progress.stage3_moved_left = True

        # ジャンプは地面にいるときだけ（空中ジャンプ不可）
        jump_rule = next(
            (
                rule
                for rule in active_rules
                if rule["action"] == "jump"
                and (
                    rule["button"] not in INPUTS
                    or rule["button"] in newly_pressed_buttons
                )
            ),
            None,
        )
        if jump_rule is not None and self.player.on_ground:
            jump_amount = action_amounts.get("jump", 1)
            if self.stage == 5 and jump_amount >= 4:
                self.progress.large_jump_used = True
            if jump_rule["button"] == "pit_ahead":
                self.progress.auto_jump_used = True
            self.player.vy = JUMP_SPEED - (jump_amount - 1) * 1.2
            self.player.on_ground = False

        defeated_before_attack = self.defeated_enemy_count
        if "attack" in actions:
            self.attack_nearby_enemy()
        elif self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.defeated_enemy_count > defeated_before_attack:
            if combined_action_active:
                self.progress.combined_action_used = True
            if any(
                rule["button"] == "enemy_ahead" and rule["action"] == "attack"
                for rule in active_rules
            ):
                self.progress.auto_attack_used = True
        for enemy in self.enemies:
            if enemy.alive:
                enemy.update()

        previous_x = self.player.x
        self.player.update(horizontal_speed, self.obstacles, self.world_width, self.pits)
        if self.stage in PEN_POSITIONS and self.stage not in self.pens_collected:
            pen_rect = get_pen_rect(self.stage)
            player_rect = pygame.Rect(
                round(self.player.x),
                round(self.player.y),
                self.player.width,
                self.player.height,
            )
            if player_rect.colliderect(pen_rect):
                self.pens_collected.add(self.stage)
                if self.stage == 3:
                    self.progress.stage3_pen_collected = True
        goal_left = STAGE_GOALS[self.stage] - GOAL_WIDTH // 2
        goal_right = goal_left + GOAL_WIDTH
        crosses_goal = (
            horizontal_speed > 0
            and previous_x + self.player.width <= goal_left
            and self.player.x + self.player.width > goal_left
        ) or (
            horizontal_speed < 0
            and previous_x >= goal_right
            and self.player.x < goal_right
        )
        if not self.goal_unlocked and crosses_goal:
            self.player.x = (
                goal_left - self.player.width
                if horizontal_speed > 0
                else float(goal_right)
            )

        if self.pits and any(
            self.player.x > pit.right for pit in self.pits
        ) and self.player.y + self.player.height <= GROUND_Y:
            self.progress.gap_crossed = True
        if self.stage == 2 and self.tutorial_step == 3:
            if self.player.x >= self.pits[0].left - self.player.width - 4:
                self.advance_tutorial()
        elif self.stage == 2 and self.tutorial_step == 8:
            if self.progress.gap_crossed:
                self.advance_tutorial()
        elif self.stage == 3 and self.tutorial_step == 15:
            if self.progress.stage3_moved_left:
                self.advance_tutorial()
        elif self.stage == 4 and self.tutorial_step == 17:
            if any(enemy.alive and abs(enemy.x - self.player.x) < 64 for enemy in self.enemies):
                self.advance_tutorial()
                self.running = False
        elif self.stage == 4 and self.tutorial_step == 22:
            if not self.enemies[0].alive:
                self.advance_tutorial()
        elif self.stage == 4 and self.tutorial_step == 23:
            if not self.enemies[1].alive:
                self.tutorial_step = 25
            elif abs(self.enemies[1].x - self.player.x) < 64:
                self.advance_tutorial()
        elif self.stage == 4 and self.tutorial_step == 24:
            if not self.enemies[-1].alive:
                self.advance_tutorial()
        self.update_stage_tutorial()
        if self.player.y > GAME_HEIGHT + 22:
            self.respawn("穴に落ちた！ ジャンプを工夫してみよう")
            return
        if self.stage >= 2 and any(
            enemy.alive
            and abs(enemy.x - self.player.x) < 27
            and self.player.y + self.player.height >= GROUND_Y - 4
            for enemy in self.enemies
        ):
            self.respawn("敵にぶつかった！ 攻撃を使おう")
            return
        player_rect = pygame.Rect(
            round(self.player.x),
            round(self.player.y),
            self.player.width,
            self.player.height,
        )
        goal_rect = pygame.Rect(
            STAGE_GOALS[self.stage] - GOAL_WIDTH // 2,
            GROUND_Y - GOAL_HEIGHT,
            GOAL_WIDTH,
            GOAL_HEIGHT,
        )
        if player_rect.colliderect(goal_rect) and not self.won:
            if not self.goal_unlocked:
                return
            self.won = True
            self.running = False
            self.stage_complete = True
            self.cleared_stages.add(self.stage)
            if self.stage in (1, 2, 3):
                self.tutorial_step = 10
            elif self.stage == 4:
                self.tutorial_step = 26
            elif self.stage in (5, 6, 7, 8, 9, 10):
                self.tutorial_step = 10  # 「次の面へ」ボタンを光らせる


def tap_rule_field(game, field, index):
    if not 0 <= index < len(game.rules):
        return
    key = "button" if field == "rule_trigger" else "action"
    rule = game.rules[index]
    choices = ACTIONS
    if key == "button":
        choices = CONDITIONS if rule["button"] in CONDITIONS else INPUTS
    current_choice = rule[key]
    if current_choice not in choices:
        rule[key] = choices[0]
    else:
        choice_index = (choices.index(current_choice) + 1) % len(choices)
        rule[key] = choices[choice_index]

    target_field, target_index = game.tutorial_target
    expected_choices = {0: "right", 1: "jump", 2: "attack"}
    expected_choice = expected_choices.get(index)
    if (
        target_field == field
        and target_index == index
        and rule[key] == expected_choice
    ):
        game.advance_tutorial()


def cycle_rule_amount(game, index):
    if not 0 <= index < len(game.rules):
        return
    rule = game.rules[index]
    if rule["action"] in ADJUSTABLE_ACTIONS:
        rule["amount"] = rule.get("amount", 1) % MAX_ACTION_AMOUNT + 1
        if (
            game.tutorial_target == ("jump_amount", None)
            and rule["action"] == "jump"
            and rule["amount"] >= 5
        ):
            game.advance_tutorial()


def toggle_run(game):
    if game.tutorial_target == ("run", None):
        if not game.running:
            game.start()
        if game.running:
            game.advance_tutorial()
        return
    if game.running:
        game.stop()
        return
    game.start()


def handle_editor_tap(
    point,
    game,
    run_rect,
    select_rect,
    workspace,
    scroll,
    mode_rect,
    next_rect,
):
    if select_rect.collidepoint(point):
        game.stop()
        game.screen = "select"
        return True
    if run_rect.collidepoint(point):
        toggle_run(game)
        return True
    if mode_rect.collidepoint(point):
        game.editor_mode = "palette" if game.editor_mode == "script" else "script"
        if game.editor_mode == "palette":
            game.stop()
            game.palette_category = (
                "action" if game.pending_event is not None else "event"
            )
            if game.tutorial_target == ("palette_mode", None):
                game.advance_tutorial()
        elif game.tutorial_target[0] in ("palette_event", "palette_action"):
            game.editor_mode = "palette"
        return True
    if next_rect.collidepoint(point):
        if game.stage_complete:
            game.start_next_stage()
        return True
    if not workspace.collidepoint(point):
        return False
    if game.editor_mode == "script" and game.stage == EXTRA_STAGE:
        tabs = get_stage3_view_layout(workspace)
        for view, rect in tabs.items():
            if rect.collidepoint(point):
                game.stage3_view = view
                return True
        if game.stage3_view == "stage":
            for location, rect in get_stage_status_layout(workspace)["locations"].items():
                if rect.collidepoint(point):
                    game.selected_stage3_location = location
                    game.editor_mode = "palette"
                    game.palette_category = "stage"
                    game.stop()
                    return True
            return False
    if game.editor_mode == "palette":
        category_rects = get_palette_category_layout(workspace, game.stage)
        for category, rect in category_rects.items():
            if rect.collidepoint(point):
                game.palette_category = category
                if game.tutorial_target == ("palette_tab", category):
                    game.advance_tutorial()
                return True
        if game.palette_category == "stage" and game.stage == EXTRA_STAGE:
            stage_layout = get_stage_builder_layout(workspace)
            for element, rect in stage_layout["elements"].items():
                if rect.collidepoint(point):
                    game.selected_stage3_element = element
                    return True
            for location, rect in stage_layout["locations"].items():
                if rect.collidepoint(point):
                    game.selected_stage3_location = location
                    return True
            if stage_layout["place"].collidepoint(point):
                game.place_stage3_element()
                return True
            return False
        for value, rect in get_palette_block_layout(workspace, game.palette_category):
            if rect.collidepoint(point):
                if game.palette_category in ("event", "cond"):
                    game.pending_event = value
                    game.palette_category = "action"
                    if game.tutorial_target == ("palette_event", value):
                        game.advance_tutorial()
                else:
                    if game.pending_event is not None:
                        game.rules.append(
                            {
                                "button": game.pending_event,
                                "action": value,
                                "amount": 1,
                            }
                        )
                        game.selected_rule = len(game.rules) - 1
                        ev = game.pending_event
                        if ev in CONDITIONS:
                            game.rule_created_label = (
                                f"もし{EVENT_LABELS_JA[ev]}なら{ACTION_LABELS_JA[value]}！"
                            )
                        else:
                            game.rule_created_label = (
                                f"{EVENT_LABELS_JA[ev]}を押すと"
                                f"{ACTION_LABELS_JA[value]}！"
                            )
                        game.rule_created_timer = 90
                        game.pending_event = None
                        game.editor_mode = "script"
                        game.stage3_view = "motion"
                    else:
                        if not 0 <= game.selected_rule < len(game.rules):
                            game.rules.append(
                                {"button": "right", "action": value, "amount": 1}
                            )
                            game.selected_rule = len(game.rules) - 1
                        else:
                            game.rules[game.selected_rule]["action"] = value
                            game.rules[game.selected_rule]["amount"] = 1
                    if game.tutorial_target == ("palette_action", value):
                        game.advance_tutorial()
                return True
        return False
    offset = 46 if game.stage == EXTRA_STAGE else 0
    for row in get_rule_layout(workspace, game.rules, scroll, offset):
        if row["trigger"].collidepoint(point):
            game.selected_rule = row["index"]
            tap_rule_field(game, "rule_trigger", row["index"])
            return True
        if row["action"].collidepoint(point):
            game.selected_rule = row["index"]
            tap_rule_field(game, "rule_action", row["index"])
            return True
        if (
            game.rules[row["index"]]["action"] in ADJUSTABLE_ACTIONS
            and row["amount"].collidepoint(point)
        ):
            game.selected_rule = row["index"]
            cycle_rule_amount(game, row["index"])
            return True
        if row["delete"].collidepoint(point):
            game.rules.pop(row["index"])
            if game.rules:
                if row["index"] < game.selected_rule:
                    game.selected_rule -= 1
                game.selected_rule = min(game.selected_rule, len(game.rules) - 1)
            else:
                game.selected_rule = -1
            return True
    return False


@lru_cache(maxsize=256)
def render_text(font, text, color):
    return font.render(text, True, color)


def draw_text(surface, font, text, color, position, anchor="topleft"):
    image = render_text(font, text, color)
    rect = image.get_rect()
    setattr(rect, anchor, position)
    surface.blit(image, rect)


def draw_button(surface, rect, label, font, color, enabled=True, text_color=(255, 255, 255)):
    fill = color if enabled else (86, 94, 105)
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, (255, 255, 255), rect, 2)
    draw_text(surface, font, label, text_color, rect.center, "center")


def draw_highlight(surface, rect):
    pulse = (pygame.time.get_ticks() // 300) % 2
    halo = rect.inflate(10 + pulse * 4, 10 + pulse * 4)
    pygame.draw.rect(surface, (255, 239, 93), halo, 4)


def get_course_coach(game):
    """9・10面用: 進行状況に合わせて、次の場面のヒントを出す。"""
    p = game.player
    n, m = game.defeated_enemy_count, len(game.enemies)
    if not game.running:
        if game.stage == 10:
            return "最後のコース！", "ギミックを組み合わせて、おうちに帰ろう。「実行」をタップ。"
        return "ルールを準備しよう", "穴・壁・敵があるよ。ルールを確認して「実行」をタップ。"
    hazards = []
    for pit in game.pits:
        if pit.left > p.x - 40:
            hazards.append((pit.left, "bigpit" if pit.width >= 100 else "pit"))
    for wall in game.obstacles:
        if wall.left > p.x - 40:
            hazards.append((wall.left, "wall"))
    for enemy in game.enemies:
        if enemy.alive and enemy.x > p.x - 20:
            hazards.append((enemy.x, "enemy"))
    if not hazards:
        if not game.all_enemies_defeated:
            return "敵が残っているよ", f"戻ってこうげき！ あと{m - n}体"
        return "ゴールが近い！", "「→」を押してゴールまで進もう。"
    x, kind = min(hazards)
    if x - p.x > 300:
        return "コースを進もう", f"「→」を押して進もう。敵 {n}/{m}体"
    return {
        "pit": ("穴が近いよ！", "「もし穴が前にあるなら」か「○」でジャンプ！"),
        "bigpit": ("大きな穴だ！", "ジャンプの数字を大きくして越えよう。"),
        "wall": ("壁だ！", "ジャンプして、壁を乗りこえよう。"),
        "enemy": ("敵だ！", "「×」か「もし敵が前にいるなら」でこうげき！"),
    }[kind]


def draw_tutorial(surface, game, fonts):
    title_font, _, small_font = fonts
    n, m = game.defeated_enemy_count, len(game.enemies)
    if game.won and game.stage not in (4, EXTRA_STAGE):
        title, prompt = WON_TEXT_JA.get(
            game.stage,
            ("ステージクリア！", f"ステージ{game.stage}をクリアしたよ。次へ進もう"),
        )
    elif game.stage == 2 and game.tutorial_step == 3:
        title = "穴の手前まで進もう"
        prompt = "穴の手前まで進もう"
    elif game.stage == 3 and game.tutorial_step == 15:
        title = "左のペンを取ろう"
        prompt = "「←」を押して左のペンを取ろう。穴は○でジャンプしてね。"
    elif game.stage == 3 and game.tutorial_step == 16:
        title = "ペンを取ったら右へ"
        if game.progress.stage3_pen_collected:
            prompt = "ペンを取ったね。右のゴールへ戻ろう。"
        else:
            prompt = "もう少し左へ進んでペンを取ろう。"
    elif game.stage == EXTRA_STAGE:
        title = "自由に作ってみよう"
        prompt = "自由にステージを作ってクリアしてみよう"
    elif game.stage in (9, 10):
        title, prompt = get_course_coach(game)
    else:
        title, prompt, _ = TUTORIAL_TEXT_JA[game.tutorial_step]
        prompt = prompt.format(n=n, m=m)
        if game.tutorial_target == ("jump_amount", None) and not any(
            rule["action"] == "jump" for rule in game.rules
        ):
            prompt = "「ブロック一覧」で「○→ジャンプ」を作ろう。"

    bubble = pygame.Rect(12, 49, SCREEN_WIDTH - 24, 82)
    pygame.draw.rect(surface, (48, 101, 111), bubble.move(0, 3))
    pygame.draw.rect(surface, (255, 255, 240), bubble)
    pygame.draw.rect(surface, (44, 105, 117), bubble, 2)
    draw_text(surface, title_font, title, (28, 82, 94), (bubble.centerx, bubble.y + 7), "midtop")
    prompt_lines = wrap_text(small_font, prompt, bubble.width - 24)
    line_height = 18
    text_y = bubble.y + 38
    for line_index, line in enumerate(prompt_lines):
        draw_text(
            surface,
            small_font,
            line,
            (40, 50, 62),
            (bubble.centerx, text_y + line_index * line_height),
            "midtop",
        )


def get_goal_hint(game):
    if game.goal_unlocked:
        return None
    hints = {
        2: "穴を越えよう",
        3: "左のペンを取って、左へ動こう",
        4: "敵をぜんぶたおそう",
        5: "ジャンプの数字を4以上にしよう",
        6: "同じボタンに右と攻撃を入れよう",
        7: "もし穴が前にあるならジャンプ",
        8: "もし敵が前にいるならこうげき",
        9: "穴を越えて敵をぜんぶたおそう",
        10: "敵をぜんぶたおして家へ帰ろう",
        EXTRA_STAGE: "配置した敵をぜんぶたおそう",
    }
    return hints.get(game.stage)


def wrap_text(font, text, max_width):
    lines = []
    current_line = ""
    for character in text:
        candidate = current_line + character
        if current_line and font.size(candidate)[0] > max_width:
            lines.append(current_line)
            current_line = character
        else:
            current_line = candidate
    if current_line:
        lines.append(current_line)
    return lines


def draw_game(surface, game, fonts, control_rects, pressed_buttons):
    title_font, _, small_font = fonts
    surface.fill((145, 211, 245), (0, 0, SCREEN_WIDTH, GAME_HEIGHT))
    pygame.draw.circle(surface, (255, 224, 110), (SCREEN_WIDTH - 48, 78), 28)

    camera_x = max(0, min(int(game.player.x - 150), game.world_width - SCREEN_WIDTH))
    for cloud_x, cloud_y in ((120, 98), (435, 145), (730, 124), (1080, 86), (1500, 140), (1970, 92), (2490, 138), (3040, 94), (3610, 130)):
        screen_x = cloud_x - camera_x
        if -90 < screen_x < SCREEN_WIDTH + 90:
            pygame.draw.ellipse(surface, (245, 250, 255), (screen_x, cloud_y, 70, 24))
            pygame.draw.ellipse(surface, (245, 250, 255), (screen_x + 16, cloud_y - 10, 38, 28))

    pygame.draw.rect(surface, (86, 184, 108), (0, GROUND_Y, SCREEN_WIDTH, GAME_HEIGHT - GROUND_Y))
    pygame.draw.rect(surface, (128, 88, 57), (0, GROUND_Y + 18, SCREEN_WIDTH, GAME_HEIGHT - GROUND_Y - 18))
    for x in range(-int(camera_x) % 42, SCREEN_WIDTH, 42):
        pygame.draw.rect(surface, (98, 198, 117), (x, GROUND_Y, 22, 8))

    for pit in game.pits:
        rect = pit.move(-camera_x, 0)
        if rect.right > 0 and rect.left < SCREEN_WIDTH:
            pygame.draw.rect(surface, (54, 91, 126), rect)
            pygame.draw.rect(surface, (76, 158, 194), (rect.left, rect.top, rect.width, 9))
            for sparkle_x in range(rect.left + 12, rect.right, 25):
                pygame.draw.circle(surface, (153, 222, 230), (sparkle_x, rect.top + 32), 3)

    for obstacle in game.obstacles:
        rect = obstacle.move(-camera_x, 0)
        if rect.right > 0 and rect.left < SCREEN_WIDTH:
            pygame.draw.rect(surface, (187, 112, 64), rect)
            pygame.draw.rect(surface, (229, 157, 91), (rect.x, rect.y, rect.width, 9))
            pygame.draw.rect(surface, (133, 78, 51), rect, 2)

    if game.stage in PEN_POSITIONS and game.stage not in game.pens_collected:
        pen_rect = get_pen_rect(game.stage, camera_x)
        pen_x = pen_rect.centerx
        if -20 < pen_x < SCREEN_WIDTH + 20:
            pygame.draw.polygon(
                surface,
                (246, 202, 71),
                (
                    (pen_rect.left + 5, pen_rect.top + 2),
                    (pen_rect.right - 2, pen_rect.top + 8),
                    (pen_rect.left + 6, pen_rect.bottom - 3),
                    (pen_rect.left + 2, pen_rect.bottom - 1),
                ),
            )
            pygame.draw.line(
                surface,
                (247, 237, 197),
                (pen_rect.left + 7, pen_rect.top + 5),
                (pen_rect.left + 6, pen_rect.bottom - 6),
                2,
            )
            pygame.draw.polygon(
                surface,
                (235, 119, 147),
                (
                    (pen_rect.left + 5, pen_rect.top + 2),
                    (pen_rect.right - 2, pen_rect.top + 8),
                    (pen_rect.right - 1, pen_rect.top + 3),
                ),
            )

    for enemy in game.enemies:
        if enemy.alive:
            enemy_rect = pygame.Rect(
                round(enemy.x - camera_x),
                GROUND_Y - enemy.height,
                enemy.width,
                enemy.height,
            )
            pygame.draw.ellipse(surface, (166, 72, 92), enemy_rect)
            pygame.draw.ellipse(surface, (222, 116, 128), (enemy_rect.x + 3, enemy_rect.y + 2, enemy_rect.width - 6, 12))
            pygame.draw.circle(surface, (255, 255, 255), (enemy_rect.x + 9, enemy_rect.y + 14), 5)
            pygame.draw.circle(surface, (255, 255, 255), (enemy_rect.x + 21, enemy_rect.y + 14), 5)
            pygame.draw.circle(surface, (48, 47, 60), (enemy_rect.x + 10, enemy_rect.y + 15), 2)
            pygame.draw.circle(surface, (48, 47, 60), (enemy_rect.x + 20, enemy_rect.y + 15), 2)

    goal_x = STAGE_GOALS[game.stage] - camera_x
    if -30 < goal_x < SCREEN_WIDTH + 30:
        gate_active = game.goal_unlocked
        if game.stage == 10:
            wall_color = (238, 195, 126) if gate_active else (145, 145, 145)
            roof_color = (166, 73, 62) if gate_active else (104, 104, 104)
            roof_edge_color = (105, 57, 55) if gate_active else (76, 76, 76)
            house = pygame.Rect(goal_x - 34, GROUND_Y - 66, 68, 66)
            chimney = pygame.Rect(house.right - 20, house.top - 29, 13, 34)
            pygame.draw.rect(surface, roof_edge_color, chimney)
            pygame.draw.rect(
                surface,
                (221, 130, 93) if gate_active else (125, 125, 125),
                chimney.inflate(-4, 0),
            )
            pygame.draw.polygon(
                surface,
                roof_color,
                (
                    (house.left - 9, house.top + 7),
                    (house.centerx, house.top - 24),
                    (house.right + 9, house.top + 7),
                ),
            )
            pygame.draw.lines(
                surface,
                roof_edge_color,
                True,
                (
                    (house.left - 9, house.top + 7),
                    (house.centerx, house.top - 24),
                    (house.right + 9, house.top + 7),
                ),
                4,
            )
            pygame.draw.rect(surface, wall_color, house)
            pygame.draw.rect(
                surface,
                (177, 115, 70) if gate_active else (113, 113, 113),
                (house.left, house.top + 5, house.width, 6),
            )
            window_color = (160, 223, 231) if gate_active else (119, 130, 135)
            window_frame = (103, 70, 53) if gate_active else (82, 82, 82)
            for window_x in (house.left + 9, house.right - 23):
                window = pygame.Rect(window_x, house.top + 19, 14, 15)
                pygame.draw.rect(surface, window_frame, window.inflate(4, 4))
                pygame.draw.rect(surface, window_color, window)
                pygame.draw.line(
                    surface,
                    window_frame,
                    (window.centerx, window.top),
                    (window.centerx, window.bottom),
                    2,
                )
                pygame.draw.line(
                    surface,
                    window_frame,
                    (window.left, window.centery),
                    (window.right, window.centery),
                    2,
                )
            door = pygame.Rect(house.centerx - 9, house.bottom - 34, 18, 34)
            pygame.draw.rect(
                surface,
                (116, 77, 52) if gate_active else (86, 86, 86),
                door,
            )
            pygame.draw.line(
                surface,
                (211, 170, 105) if gate_active else (150, 150, 150),
                (door.centerx, door.top + 2),
                (door.centerx, door.bottom - 1),
                2,
            )
            pygame.draw.rect(
                surface,
                (255, 220, 92) if gate_active else (175, 175, 175),
                (door.right - 4, door.centery, 3, 3),
            )
            pygame.draw.rect(
                surface,
                (103, 70, 53) if gate_active else (82, 82, 82),
                (house.left - 5, GROUND_Y - 5, house.width + 10, 5),
            )
            goal_label = "おうち"
            draw_text(
                surface,
                small_font,
                goal_label,
                (73, 218, 147) if gate_active else (134, 139, 150),
                (goal_x, GROUND_Y - 76),
                "midbottom",
            )
        else:
            pulse = pygame.time.get_ticks() / 360
            glow = 7 + round((1 + pygame.math.Vector2(1, 0).rotate_rad(pulse).x) * 5)
            goal_color = (73, 218, 147) if gate_active else (134, 139, 150)
            pygame.draw.ellipse(
                surface,
                (86, 177, 152) if gate_active else (128, 140, 153),
                pygame.Rect(goal_x - 17 - glow, GROUND_Y - 112 - glow, 42 + glow * 2, 112 + glow * 2),
                3,
            )
            pygame.draw.rect(
                surface,
                (54, 142, 106) if gate_active else (91, 101, 114),
                (goal_x - GOAL_WIDTH // 2, GROUND_Y - GOAL_HEIGHT, GOAL_WIDTH, GOAL_HEIGHT),
            )
            pygame.draw.ellipse(
                surface,
                (139, 255, 189) if gate_active else (182, 187, 195),
                (goal_x - 8, GROUND_Y - 101, 16, 95),
            )
            flag_swing = round(8 * pygame.math.Vector2(1, 0).rotate_rad(pulse).y)
            flag_color = (255, 224, 91) if gate_active else (179, 183, 190)
            pygame.draw.polygon(
                surface,
                flag_color,
                [
                    (goal_x + 2, GROUND_Y - 112),
                    (goal_x + 42, GROUND_Y - 102 + flag_swing),
                    (goal_x + 2, GROUND_Y - 88),
                ],
            )
            goal_label = "ゴール"
            draw_text(surface, small_font, goal_label, goal_color, (goal_x + 15, GROUND_Y - 126), "midbottom")

    goal_hint = get_goal_hint(game)
    if goal_hint and -30 < goal_x < SCREEN_WIDTH + 30:
        hint_rect = pygame.Rect(
            max(8, min(SCREEN_WIDTH - 258, goal_x - 125)), 138, 250, 31
        )
        pygame.draw.rect(surface, (64, 79, 97), hint_rect, border_radius=8)
        pygame.draw.rect(surface, (255, 222, 107), hint_rect, 2, border_radius=8)
        draw_text(surface, small_font, goal_hint, (255, 250, 223), hint_rect.center, "center")

    player_rect = pygame.Rect(round(game.player.x - camera_x), round(game.player.y), game.player.width, game.player.height)
    pygame.draw.rect(surface, (20, 23, 31), player_rect)
    eye_center = (player_rect.centerx, player_rect.centery)
    pygame.draw.circle(surface, (255, 255, 255), eye_center, 9)
    pygame.draw.circle(surface, (20, 23, 31), eye_center, 4)

    pygame.draw.rect(surface, (29, 42, 59), (0, 0, SCREEN_WIDTH, 40))
    title = "コン部の冒険"
    hint = "エクストラ" if game.stage == EXTRA_STAGE else f"ステージ {game.stage}"
    draw_text(surface, title_font, title, (255, 255, 255), (18, 8))
    draw_text(surface, small_font, hint, (212, 225, 238), (SCREEN_WIDTH - 18, 12), "topright")

    progress = min(1.0, game.player.x / max(1, game.world_width - 70))
    pygame.draw.rect(surface, (53, 65, 80), (18, 52, 200, 8))
    pygame.draw.rect(surface, (255, 205, 79), (18, 52, int(200 * progress), 8))
    pen_count = len(game.pens_collected)
    pen_label = f"ペン {pen_count}/10"
    draw_text(surface, small_font, pen_label, (255, 239, 177), (SCREEN_WIDTH - 18, 47), "topright")
    if game.stage in PEN_POSITIONS and game.stage not in game.pens_collected:
        stage_pen_label = "未入手"
        draw_text(
            surface,
            small_font,
            stage_pen_label,
            (255, 239, 177),
            (SCREEN_WIDTH - 18, 61),
            "topright",
        )
    elif game.stage in PEN_POSITIONS:
        stage_pen_label = "入手済"
        draw_text(
            surface,
            small_font,
            stage_pen_label,
            (255, 239, 177),
            (SCREEN_WIDTH - 18, 61),
            "topright",
        )
    for button, rect in control_rects.items():
        draw_button(
            surface,
            rect,
            EVENT_LABELS_JA[button],
            title_font,
            (54, 91, 135),
            enabled=game.running and button in pressed_buttons,
        )
        if game.tutorial_target[0] == "control" and button in game.tutorial_target[1].split("+"):
            draw_highlight(surface, rect)
    if game.running and any(
        rule["action"] == "attack"
        and game.event_is_active(rule["button"], pressed_buttons)
        for rule in game.rules
    ):
        attack_x = round(
            game.player.x
            - camera_x
            - 10
            if game.facing_direction < 0
            else game.player.x - camera_x + game.player.width + 10
        )
        attack_y = round(game.player.y + game.player.height // 2)
        pygame.draw.circle(surface, (255, 242, 122), (attack_x, attack_y), 13, 3)
    if game.won:
        banner = game.stage_clear_labels[game.stage - 1]
        draw_text(surface, title_font, banner, (255, 255, 255), (SCREEN_WIDTH // 2, 78), "midtop")
    draw_tutorial(surface, game, fonts)
    if game.failure_notice_timer:
        notice = pygame.Rect(26, 138, SCREEN_WIDTH - 52, 32)
        pygame.draw.rect(surface, (174, 71, 68), notice, border_radius=8)
        pygame.draw.rect(surface, (255, 230, 188), notice, 2, border_radius=8)
        draw_text(surface, small_font, game.failure_message, (255, 255, 255), notice.center, "center")


def get_rule_layout(workspace, rules, scroll, top_offset=0):
    layout = []
    card_height = 100
    first_index = max(0, (scroll - 1) // 108)
    last_index = min(
        len(rules),
        (workspace.height - top_offset + scroll - 8) // 108 + 1,
    )
    for index in range(first_index, last_index):
        y = workspace.y + top_offset + 8 + index * 108 - scroll
        card = pygame.Rect(workspace.x + 8, y, workspace.width - 16, card_height)
        if rules[index]["button"] in CONDITIONS:
            # もしブロックは2段のカード
            trigger = pygame.Rect(card.x + 50, card.y + 8, 168, 40)
            action = pygame.Rect(card.x + 10, card.y + 54, 80, 40)
            amount = pygame.Rect(card.x + 96, card.y + 57, 34, 34)
        else:
            trigger = pygame.Rect(card.x + 10, card.y + 28, 44, 44)
            action = pygame.Rect(card.x + 126, card.y + 28, 70, 44)
            amount = pygame.Rect(card.x + 202, card.y + 33, 34, 34)
        delete = pygame.Rect(card.right - 48, card.y + 28, 44, 44)
        layout.append(
            {
                "index": index,
                "card": card,
                "trigger": trigger,
                "action": action,
                "amount": amount,
                "delete": delete,
            }
        )
    return layout


def max_rule_scroll(workspace, rules, top_offset=0):
    return max(0, len(rules) * 108 - workspace.height + top_offset + 12)


def get_stage3_view_layout(workspace):
    gap = 8
    tab_width = (workspace.width - 16 - gap) // 2
    y = workspace.y + 6
    return {
        "motion": pygame.Rect(workspace.x + 8, y, tab_width, 34),
        "stage": pygame.Rect(workspace.x + 16 + tab_width, y, tab_width, 34),
    }


def get_stage_status_layout(workspace):
    gap = 8
    panel_width = (workspace.width - 32 - gap * 2) // 3
    panel_height = 140
    panel_y = workspace.y + 82
    locations = {
        location: pygame.Rect(
            workspace.x + 16 + (index % 3) * (panel_width + gap),
            panel_y + (index // 3) * (panel_height + 8),
            panel_width,
            panel_height,
        )
        for index, location in enumerate(STAGE3_LOCATIONS)
    }
    return {"locations": locations}


def get_stage3_rule_scroll(workspace, game):
    if game.stage == EXTRA_STAGE:
        if game.stage3_view != "motion":
            return 0
        return max_rule_scroll(workspace, game.rules, 46)
    return max_rule_scroll(workspace, game.rules)


def get_palette_category_layout(workspace, stage=1):
    categories = (
        ("event",)
        + (("cond",) if stage >= 7 else ())
        + ("action",)
        + (("stage",) if stage == EXTRA_STAGE else ())
    )
    category_gap = 8
    category_width = (
        workspace.width - 16 - category_gap * (len(categories) - 1)
    ) // len(categories)
    category_y = workspace.y + 6
    return {
        category: pygame.Rect(
            workspace.x + 8 + index * (category_width + category_gap),
            category_y,
            category_width,
            34,
        )
        for index, category in enumerate(categories)
    }


def get_palette_blocks(category):
    if category == "event":
        return EVENT_PALETTE
    if category == "cond":
        return CONDITION_PALETTE
    return PALETTE_BLOCKS_JA


def get_palette_block_layout(workspace, category):
    blocks = get_palette_blocks(category)
    gap = 8
    columns = 2
    block_width = (workspace.width - 24 - gap) // columns
    return [
        (
            value,
            pygame.Rect(
                workspace.x + 8 + (index % columns) * (block_width + gap),
                workspace.y + 46 + (index // columns) * 60,
                block_width,
                54,
            ),
        )
        for index, (value, _) in enumerate(blocks)
    ]


def get_stage_builder_layout(workspace):
    button_gap = 8
    button_width = (workspace.width - 32 - button_gap * 2) // 3
    elements = {
        element: pygame.Rect(
            workspace.x + 16 + index * (button_width + button_gap),
            workspace.y + 94,
            button_width,
            58,
        )
        for index, element in enumerate(STAGE3_ELEMENT_TYPES)
    }
    locations = {
        location: pygame.Rect(
            workspace.x + 16 + (index % 3) * (button_width + button_gap),
            workspace.y + 184 + (index // 3) * 60,
            button_width,
            48,
        )
        for index, location in enumerate(STAGE3_LOCATIONS)
    }
    return {
        "elements": elements,
        "locations": locations,
        "place": pygame.Rect(
            workspace.x + 16,
            workspace.y + 314,
            workspace.width - 32,
            56,
        ),
    }


def draw_editor(
    surface,
    game,
    fonts,
    workspace,
    run_rect,
    select_rect,
    scroll,
    mode_rect,
    next_rect,
):
    _, _, small_font = fonts
    surface.fill((36, 44, 58), (0, GAME_HEIGHT, SCREEN_WIDTH, SCREEN_HEIGHT - GAME_HEIGHT))

    run_label = "停止" if game.running else "実行"
    run_color = (219, 108, 91) if game.running else (43, 166, 112)
    draw_button(surface, run_rect, run_label, small_font, run_color)
    if game.tutorial_target == ("run", None):
        draw_highlight(surface, run_rect)
    select_label = "面選択"
    draw_button(surface, select_rect, select_label, small_font, (75, 105, 163))
    mode_label = "ルールを見る" if game.editor_mode == "palette" else "ブロック一覧"
    draw_button(surface, mode_rect, mode_label, small_font, (75, 105, 163))
    if game.tutorial_target == ("palette_mode", None):
        draw_highlight(surface, mode_rect)
    next_stage = min(game.stage + 1, EXTRA_STAGE)
    if game.stage < 10:
        stage_label = f"{next_stage}面へ →"
    elif game.stage == 10:
        stage_label = "EXTRAへ →"
    else:
        stage_label = "最終面"
    stage_enabled = game.stage_complete and game.stage < EXTRA_STAGE
    draw_button(
        surface,
        next_rect,
        stage_label,
        small_font,
        (56, 133, 109),
        enabled=stage_enabled,
    )
    if game.tutorial_target == ("stage2", None):
        draw_highlight(surface, next_rect)

    pygame.draw.rect(surface, (48, 59, 76), workspace)
    pygame.draw.rect(surface, (81, 96, 116), workspace, 2)
    if game.editor_mode == "palette":
        category_labels = {
            "event": "イベント",
            "cond": "もし",
            "action": "うごき",
            "stage": "ステージ",
        }
        for category, rect in get_palette_category_layout(
            workspace, game.stage
        ).items():
            active = game.palette_category == category
            color = (69, 133, 190) if active else (69, 82, 103)
            draw_button(surface, rect, category_labels[category], small_font, color)
            if game.tutorial_target == ("palette_tab", category):
                draw_highlight(surface, rect)

        if game.palette_category == "stage" and game.stage == EXTRA_STAGE:
            stage_layout = get_stage_builder_layout(workspace)
            element_labels = STAGE3_ELEMENT_LABELS_JA
            location_labels = STAGE3_LOCATION_LABELS_JA
            draw_text(
                surface,
                small_font,
                "配置するもの",
                (221, 231, 244),
                (workspace.centerx, workspace.y + 64),
                "center",
            )
            for element, rect in stage_layout["elements"].items():
                active = game.selected_stage3_element == element
                draw_button(
                    surface,
                    rect,
                    element_labels[element],
                    small_font,
                    (207, 115, 67) if active else (106, 87, 77),
                )
            draw_text(
                surface,
                small_font,
                "置く場所",
                (221, 231, 244),
                (workspace.centerx, workspace.y + 154),
                "center",
            )
            for location, rect in stage_layout["locations"].items():
                active = game.selected_stage3_location == location
                draw_button(
                    surface,
                    rect,
                    location_labels[location],
                    small_font,
                    (69, 133, 190) if active else (69, 82, 103),
                )
            draw_button(
                surface,
                stage_layout["place"],
                "ここに置く",
                small_font,
                (43, 166, 112),
            )
        else:
            block_color = {
                "event": (61, 143, 197),
                "cond": (150, 100, 200),
            }.get(game.palette_category, (227, 159, 57))
            for (block_value, rect), (_, label) in zip(
                get_palette_block_layout(
                    workspace, game.palette_category
                ),
                get_palette_blocks(game.palette_category),
            ):
                pygame.draw.rect(surface, block_color, rect)
                pygame.draw.rect(
                    surface,
                    (255, 224, 153),
                    pygame.Rect(rect.x + 10, rect.y - 3, 32, 7),
                )
                lines = wrap_text(small_font, label, rect.width - 12)
                line_height = small_font.get_linesize()
                text_y = rect.centery - len(lines) * line_height // 2
                for line_index, line in enumerate(lines[:2]):
                    draw_text(
                        surface,
                        small_font,
                        line,
                        (255, 255, 255),
                        (rect.centerx, text_y + line_index * line_height),
                        "midtop",
                    )
                if game.tutorial_target in (
                    ("palette_event", block_value),
                    ("palette_action", block_value),
                ):
                    draw_highlight(surface, rect)
    else:
        top_offset = 46 if game.stage == EXTRA_STAGE else 0
        if game.stage == EXTRA_STAGE:
            view_labels = {"motion": "動き", "stage": "ステージ状況"}
            for view, rect in get_stage3_view_layout(workspace).items():
                active = game.stage3_view == view
                draw_button(
                    surface,
                    rect,
                    view_labels[view],
                    small_font,
                    (69, 133, 190) if active else (69, 82, 103),
                )

        if game.stage == EXTRA_STAGE and game.stage3_view == "stage":
            status_layout = get_stage_status_layout(workspace)
            location_labels = STAGE3_LOCATION_LABELS_JA
            element_labels = STAGE3_ELEMENT_LABELS_JA
            draw_text(
                surface,
                small_font,
                "場所をタップすると編集できます",
                (221, 231, 244),
                (workspace.centerx, workspace.y + 62),
                "center",
            )
            element_colors = {
                "pit": (74, 158, 194),
                "enemy": (184, 82, 105),
                "obstacle": (187, 112, 64),
            }
            for location, rect in status_layout["locations"].items():
                pygame.draw.rect(surface, (58, 72, 91), rect)
                pygame.draw.rect(surface, (105, 124, 146), rect, 2)
                draw_text(
                    surface,
                    small_font,
                    location_labels[location],
                    (255, 255, 255),
                    (rect.centerx, rect.y + 8),
                    "midtop",
                )
                placements = [
                    element
                    for element, placed_location in game.stage3_elements
                    if placed_location == location
                ]
                if not placements:
                    empty_label = "なし"
                    draw_text(
                        surface,
                        small_font,
                        empty_label,
                        (164, 184, 198),
                        (rect.centerx, rect.centery + 12),
                        "center",
                    )
                else:
                    for index, element in enumerate(placements):
                        item_rect = pygame.Rect(
                            rect.x + 7,
                            rect.y + 35 + index * 29,
                            rect.width - 14,
                            24,
                        )
                        pygame.draw.rect(
                            surface,
                            element_colors[element],
                            item_rect,
                        )
                        pygame.draw.circle(
                            surface,
                            (255, 255, 255),
                            (item_rect.x + 9, item_rect.centery),
                            3,
                        )
                        draw_text(
                            surface,
                            small_font,
                            element_labels[element],
                            (255, 255, 255),
                            (item_rect.x + 16, item_rect.centery),
                            "midleft",
                        )
        else:
            clip = surface.get_clip()
            surface.set_clip(workspace)
            event_labels = EVENT_LABELS_JA
            action_labels = ACTION_LABELS_JA
            for row in get_rule_layout(
                workspace, game.rules, scroll, top_offset
            ):
                if row["card"].bottom < workspace.top or row["card"].top > workspace.bottom:
                    continue
                pygame.draw.rect(surface, (245, 177, 66), row["card"])
                if row["index"] == game.selected_rule:
                    pygame.draw.rect(surface, (255, 239, 93), row["card"], 3)
                is_condition = game.rules[row["index"]]["button"] in CONDITIONS
                draw_button(
                    surface,
                    row["trigger"],
                    event_labels.get(game.rules[row["index"]]["button"], "？"),
                    small_font,
                    (255, 223, 161),
                    text_color=(45, 49, 56),
                )
                if is_condition:
                    draw_text(
                        surface,
                        small_font,
                        "もし",
                        (45, 49, 56),
                        (row["card"].x + 10, row["trigger"].centery),
                        "midleft",
                    )
                    draw_text(
                        surface,
                        small_font,
                        "なら",
                        (45, 49, 56),
                        (row["trigger"].right + 4, row["trigger"].centery),
                        "midleft",
                    )
                else:
                    draw_text(
                        surface,
                        small_font,
                        "を押すと",
                        (45, 49, 56),
                        (row["trigger"].right + 4, row["trigger"].centery),
                        "midleft",
                    )
                draw_button(
                    surface,
                    row["action"],
                    action_labels.get(game.rules[row["index"]]["action"], "？"),
                    small_font,
                    (255, 223, 161),
                    text_color=(45, 49, 56),
                )
                action = game.rules[row["index"]]["action"]
                action_verb = ACTION_VERBS_JA.get(action, "")
                if action in ADJUSTABLE_ACTIONS:
                    amount = game.rules[row["index"]].get("amount", 1)
                    pygame.draw.rect(
                        surface,
                        (255, 255, 240),
                        row["amount"],
                    )
                    pygame.draw.rect(
                        surface,
                        (45, 49, 56),
                        row["amount"],
                        2,
                    )
                    draw_text(
                        surface,
                        small_font,
                        str(amount),
                        (45, 49, 56),
                        row["amount"].center,
                        "center",
                    )
                    verb_position = (
                        row["amount"].right + 4,
                        row["amount"].centery,
                    )
                else:
                    verb_position = (
                        row["action"].right + 5,
                        row["action"].centery,
                    )
                draw_text(
                    surface,
                    small_font,
                    action_verb,
                    (45, 49, 56),
                    verb_position,
                    "midleft",
                )
                draw_button(surface, row["delete"], "×", small_font, (192, 83, 72))
                target_type, target_index = game.tutorial_target
                if (
                    game.tutorial_target == ("jump_amount", None)
                    and action == "jump"
                ):
                    draw_highlight(surface, row["amount"])
                elif target_index == row["index"]:
                    if target_type == "rule_trigger":
                        draw_highlight(surface, row["trigger"])
                    elif target_type == "rule_action":
                        draw_highlight(surface, row["action"])
            surface.set_clip(clip)

            scroll_limit = get_stage3_rule_scroll(workspace, game)
            if scroll_limit > 0:
                track_y = workspace.y + top_offset + 8
                track_height = workspace.height - top_offset - 16
                track = pygame.Rect(workspace.right - 9, track_y, 4, track_height)
                pygame.draw.rect(surface, (89, 104, 123), track)
                thumb_h = max(
                    24,
                    round(
                        track.height
                        * (workspace.height - top_offset)
                        / (len(game.rules) * 108)
                    ),
                )
                thumb_y = track.y + round(
                    (track.height - thumb_h) * scroll / scroll_limit
                )
                pygame.draw.rect(
                    surface,
                    (202, 216, 233),
                    (track.x - 4, thumb_y, track.width + 8, thumb_h),
                )

            if not game.rules:
                empty_text = "ブロック一覧からイベントを追加"
                draw_text(surface, small_font, empty_text, (162, 176, 195), workspace.center, "center")

    if game.running:
        dimmer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT - GAME_HEIGHT), pygame.SRCALPHA)
        dimmer.fill((8, 14, 25, 105))
        surface.blit(dimmer, (0, GAME_HEIGHT))
        draw_button(surface, run_rect, "停止", small_font, (219, 108, 91))

    if game.rule_created_timer:
        message = pygame.Rect(22, workspace.y + 10, SCREEN_WIDTH - 44, 52)
        pygame.draw.rect(surface, (43, 166, 112), message, border_radius=10)
        pygame.draw.rect(surface, (255, 244, 172), message, 3, border_radius=10)
        draw_text(surface, small_font, "ルール完成！", (255, 255, 255), (message.centerx, message.y + 7), "midtop")
        draw_text(surface, small_font, game.rule_created_label, (255, 249, 213), (message.centerx, message.bottom - 8), "midbottom")


def get_stage_select_layout():
    stages = {
        stage: pygame.Rect(
            16 + (stage - 1) % 2 * 186,
            154 + (stage - 1) // 2 * 72,
            172,
            62,
        )
        for stage in range(1, 11)
    }
    stages[EXTRA_STAGE] = pygame.Rect(28, 532, SCREEN_WIDTH - 56, 70)
    return stages


def draw_menu_background(surface):
    surface.fill((145, 211, 245))
    pygame.draw.circle(surface, (255, 224, 110), (SCREEN_WIDTH - 58, 90), 34)
    pygame.draw.ellipse(surface, (192, 230, 246), (24, 112, 78, 28))
    pygame.draw.ellipse(surface, (192, 230, 246), (46, 99, 45, 37))
    pygame.draw.ellipse(surface, (192, 230, 246), (260, 154, 90, 30))
    pygame.draw.rect(surface, (86, 184, 108), (0, 675, SCREEN_WIDTH, 169))
    pygame.draw.rect(surface, (128, 88, 57), (0, 706, SCREEN_WIDTH, 138))


def draw_title_screen(surface, fonts, start_rect):
    title_font, _, _ = fonts
    draw_menu_background(surface)
    title = "コン部の冒険"
    draw_text(
        surface,
        title_font,
        title,
        (41, 79, 104),
        (SCREEN_WIDTH // 2, 180),
        "center",
    )
    start_label = "スタート"
    draw_button(surface, start_rect, start_label, title_font, (43, 166, 112))


def draw_stage_select(surface, game, fonts, back_rect):
    title_font, _, small_font = fonts
    draw_menu_background(surface)
    title = "ステージをえらぶ"
    draw_text(surface, title_font, title, (41, 79, 104), (SCREEN_WIDTH // 2, 42), "midtop")
    collected = len(game.pens_collected)
    pen_progress = f"ペン {collected}/10"
    draw_text(surface, small_font, pen_progress, (65, 92, 111), (SCREEN_WIDTH // 2, 91), "midtop")
    stage_rects = get_stage_select_layout()
    for stage in range(1, 11):
        rect = stage_rects[stage]
        unlocked = game.stage_is_unlocked(stage)
        color = (69, 133, 190) if unlocked else (86, 94, 105)
        label = f"{stage}面"
        draw_button(surface, rect, label, small_font, color, enabled=unlocked)

    extra_rect = stage_rects[EXTRA_STAGE]
    extra_unlocked = game.stage_is_unlocked(EXTRA_STAGE)
    extra_label = "エクストラ：自由制作"
    draw_button(
        surface,
        extra_rect,
        extra_label,
        small_font,
        (95, 122, 91),
        enabled=extra_unlocked,
    )
    back_label = "タイトルへ戻る"
    draw_button(surface, back_rect, back_label, small_font, (75, 105, 163))


async def main():
    pygame.init()
    pygame.display.set_caption("コン部の冒険")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    title_font, _ = choose_font(22)
    small_font, _ = choose_font(16)
    fonts = (title_font, small_font, small_font)

    game = BlockGame()
    workspace_top = GAME_HEIGHT + 63
    workspace_bottom = SCREEN_HEIGHT - 12
    workspace = pygame.Rect(14, workspace_top, SCREEN_WIDTH - 28, workspace_bottom - workspace_top)
    run_rect = pygame.Rect(8, GAME_HEIGHT + 10, 78, 44)
    mode_rect = pygame.Rect(91, GAME_HEIGHT + 10, 104, 44)
    stage_rect = pygame.Rect(201, GAME_HEIGHT + 10, 78, 44)
    next_rect = pygame.Rect(285, GAME_HEIGHT + 10, 97, 44)
    title_start_rect = pygame.Rect(78, 420, SCREEN_WIDTH - 156, 66)
    stage_back_rect = pygame.Rect(52, 754, SCREEN_WIDTH - 104, 56)
    control_y = GAME_HEIGHT - 62
    control_width = 48
    control_margin = 8
    control_gap = (
        SCREEN_WIDTH - control_margin * 2 - len(CONTROL_ORDER) * control_width
    ) / (len(CONTROL_ORDER) - 1)
    control_rects = {
        button: pygame.Rect(
            round(control_margin + index * (control_width + control_gap)),
            control_y,
            control_width,
            52,
        )
        for index, button in enumerate(CONTROL_ORDER)
    }
    scroll = 0
    mouse_finger_id = -1  # マウスを「指」として扱うための疑似ID
    finger_controls = {}
    pressed_buttons = set()
    scroll_finger = None
    last_scroll_y = 0

    def to_point(event):
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
            return (round(event.x * SCREEN_WIDTH), round(event.y * SCREEN_HEIGHT))
        return event.pos

    while True:
        for raw_event in pygame.event.get():
            event = raw_event
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            # タッチ由来のマウスイベントは無視（指イベントと二重処理しない）
            if event.type in (
                pygame.MOUSEBUTTONDOWN,
                pygame.MOUSEMOTION,
                pygame.MOUSEBUTTONUP,
            ):
                if getattr(event, "touch", False):
                    continue
                if event.type == pygame.MOUSEBUTTONDOWN and event.button != 1:
                    continue
                if event.type == pygame.MOUSEMOTION and not event.buttons[0]:
                    continue
                if event.type == pygame.MOUSEBUTTONUP and event.button != 1:
                    continue
                event = pygame.event.Event(
                    {
                        pygame.MOUSEBUTTONDOWN: pygame.FINGERDOWN,
                        pygame.MOUSEMOTION: pygame.FINGERMOTION,
                        pygame.MOUSEBUTTONUP: pygame.FINGERUP,
                    }[raw_event.type],
                    x=raw_event.pos[0] / SCREEN_WIDTH,
                    y=raw_event.pos[1] / SCREEN_HEIGHT,
                    finger_id=mouse_finger_id,
                )
            if event.type == pygame.FINGERDOWN:
                point = (round(event.x * SCREEN_WIDTH), round(event.y * SCREEN_HEIGHT))
                if game.screen == "title":
                    if title_start_rect.collidepoint(point):
                        game.screen = "select"
                    continue
                if game.screen == "select":
                    if stage_back_rect.collidepoint(point):
                        game.screen = "title"
                        continue
                    for stage, rect in get_stage_select_layout().items():
                        if rect.collidepoint(point):
                            game.select_stage(stage)
                            if game.screen == "game":
                                scroll = 0
                                finger_controls.clear()
                            break
                    continue
                control = next(
                    (button for button, rect in control_rects.items() if rect.collidepoint(point)),
                    None,
                )
                if control is not None:
                    finger_controls[event.finger_id] = control
                    continue
                if handle_editor_tap(
                    point,
                    game,
                    run_rect,
                    stage_rect,
                    workspace,
                    scroll,
                    mode_rect,
                    next_rect,
                ):
                    scroll = min(scroll, get_stage3_rule_scroll(workspace, game))
                    continue
                if workspace.collidepoint(point):
                    scroll_finger = event.finger_id
                    last_scroll_y = point[1]
            if event.type == pygame.FINGERMOTION and event.finger_id == scroll_finger:
                point_y = round(event.y * SCREEN_HEIGHT)
                max_scroll = get_stage3_rule_scroll(workspace, game)
                scroll = max(0, min(max_scroll, scroll + last_scroll_y - point_y))
                last_scroll_y = point_y
                if not workspace.collidepoint(
                    (round(event.x * SCREEN_WIDTH), point_y)
                ):
                    scroll_finger = None
            if event.type == pygame.FINGERUP:
                finger_controls.pop(event.finger_id, None)
                if event.finger_id == scroll_finger:
                    scroll_finger = None

        pressed_buttons = set(finger_controls.values()) if game.screen == "game" else set()
        game.update(pressed_buttons)
        if game.screen == "title":
            draw_title_screen(screen, fonts, title_start_rect)
        elif game.screen == "select":
            draw_stage_select(screen, game, fonts, stage_back_rect)
        else:
            draw_game(screen, game, fonts, control_rects, pressed_buttons)
            draw_editor(
                screen,
                game,
                fonts,
                workspace,
                run_rect,
                stage_rect,
                scroll,
                mode_rect,
                next_rect,
            )
        pygame.display.flip()
        clock.tick(FPS)
        await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
