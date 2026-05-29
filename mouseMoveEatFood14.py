import pygame
import sys
import random
import time
import math
import ctypes
from ctypes import wintypes
import socket
import threading
import json
import os
import pickle

# Windows API 常量
VK_LWIN = 0x5B  # 左Windows键
VK_RWIN = 0x5C  # 右Windows键

# ====================== 游戏配置常量（方便修改）======================
# 各关卡过关条件
LEVEL_1_SCORE_TARGET = 200     # 第一关：吃食物达到指定分数
LEVEL_3_SCORE_TARGET = 300    # 第三关：点击交互达到指定分数
LEVEL_5_NUMBER_TARGET = 15     # 第五关：数字点击正确次数
LEVEL_6_KEYBOARD_TARGET = 15  # 第六关：键盘练习正确次数
LEVEL_7_MEMORY_TARGET = 8      # 第七关：翻翻乐配对成功次数
LEVEL_8_ARCHERY_TARGET = 10    # 第八关：弓箭射击命中次数
LEVEL_9_SNAKE_LENGTH = 20      # 第九关：贪吃蛇通关长度
LEVEL_10_MATH_TARGET = 10      # 第十关：加法运算正确次数
LEVEL_11_TANK_ENEMIES = 30      # 第十一关：坦克大战需要消灭的敌人数量
# 初始化 Pygame
pygame.init()
# 设置全屏模式（兼容Windows 7）
screen_info = pygame.display.Info()
screen_width = screen_info.current_w
screen_height = screen_info.current_h

# 尝试创建显示窗口，添加兼容性标志
try:
    screen = pygame.display.set_mode((screen_width, screen_height), pygame.FULLSCREEN | pygame.DOUBLEBUF)
except:
    try:
        screen = pygame.display.set_mode((screen_width, screen_height), pygame.FULLSCREEN)
    except:
        # 如果全屏失败，使用窗口模式
        screen = pygame.display.set_mode((800, 600))
        screen_width = 800
        screen_height = 600

pygame.display.set_caption("小动物吃食物")

# 设置时钟（控制帧率）
clock = pygame.time.Clock()

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PINK = (255, 182, 193)
LIGHT_PINK = (255, 204, 213)
YELLOW = (255, 215, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
BROWN = (139, 69, 19)
PURPLE = (128, 0, 128)
ORANGE = (255, 165, 0)
MAZE_RED = (200, 0, 0)
FINISH_COLOR = (0, 200, 0)
LIGHT_BLUE = (173, 216, 230)
SKY_BLUE = (135, 206, 235)

# ====================== 服务器配置和排行榜变量 ======================
# 全局列表存储所有学生的名字和得分
allNamesDefens = []
# 读取学生信息和服务器连接信息
wanJiaName = ""
server_ip = ''
server_port = 9998

# 尝试从配置文件读取学生信息
try:
    if os.path.exists('student_info.pkl'):
        with open('student_info.pkl', 'rb') as f:
            student_info = pickle.load(f)
        wanJiaName = student_info['name']
        server_ip = student_info['server_ip']
        server_port = student_info['server_port']
        print(f"✅ 成功读取玩家名称: {wanJiaName}")
        print(f"✅ 服务器连接信息: {server_ip}:{server_port}")
        # 删除临时文件
        os.remove('student_info.pkl')
    else:
        print("⚠️ 未找到 student_info.pkl，使用默认配置")
except Exception as e:
    print(f"⚠️ 读取学生信息失败: {e}")

# 客户端socket连接
client_socket = None
# 关闭标志 - 用于接收服务器关闭指令
should_shutdown = False


# 游戏变量
score = 0
food_pos = (0, 0)
key_press_order = []
explosion_particles = []
explosion_active = False
game_stage = 1  # 1:吃食物 2:迷宫 3:点击交互 4:字母下落 5:数字点击 6:键盘练习 7:翻翻乐 8:弓箭射击 9:贪吃蛇 10:加法运算
snake_game = None  # 蛇游戏实例
maze_complete = False
confetti_particles = []
memory_game = None  # 翻翻乐游戏实例

# 食物类型定义
FOOD_TYPES = [
    {
        "name": "巧克力甜甜圈",
        "score": 1,
        "color": BROWN,
        "draw_func": lambda pos, size, alpha: draw_donut(pos, size, BROWN, alpha)
    },
    {
        "name": "抹茶甜甜圈",
        "score": 2,
        "color": GREEN,
        "draw_func": lambda pos, size, alpha: draw_donut(pos, size, GREEN, alpha)
    },
    {
        "name": "草莓",
        "score": 3,
        "color": RED,
        "draw_func": lambda pos, size, alpha: draw_strawberry(pos, size, RED, alpha)
    },
    {
        "name": "蓝莓甜甜圈",
        "score": 2,
        "color": PURPLE,
        "draw_func": lambda pos, size, alpha: draw_donut(pos, size, PURPLE, alpha)
    },
    {
        "name": "橙子切片",
        "score": 4,
        "color": ORANGE,
        "draw_func": lambda pos, size, alpha: draw_orange(pos, size, ORANGE, alpha)
    }
]
current_food = None
food_alpha = 0
food_fade_speed = 8

# 猫咪动画变量
ear_animation_frame = 0
ear_animation_speed = 0.2
ear_offset = 0
tail_animation_frame = 0
tail_animation_speed = 0.3
tail_offset_x = 0
tail_offset_y = 0

# 迷宫相关定义
MAZE_WALLS = [
    (100, 100, 10, screen_height - 200),
    (screen_width - 110, 100, 10, screen_height - 200),
    (100, 100, screen_width - 200, 10),
    (100, screen_height - 110, screen_width - 200, 10),
    (200, 100, 10, 300),
    (200, 500, 10, screen_height - 600),
    (400, 200, 300, 10),
    (400, 600, 300, 10),
    (800, 100, 10, 400),
    (800, 600, 10, screen_height - 700),
    (600, 300, 10, 400),
    (300, 400, 200, 10),
    (900, 400, 200, 10),
    (500, 700, 400, 10),
    (1000, 200, 10, 500),
    (700, 800, 300, 10),
    (400, 900, 200, 10),
]
MAZE_START = (150, 150)
MAZE_FINISH = (screen_width - 200, screen_height - 200)
maze_cat_pos = list(MAZE_START)
MAZE_WALL_THICKNESS = 10
CAT_RADIUS = 40
MOVE_SPEED = 5  # 小猫移动速度

# 第三关核心变量（鼠标悬停检测）
animal_types = [
    {"name": "小兔子", "color": PINK, "size": 60},
    {"name": "小狗狗", "color": BROWN, "size": 70},
    {"name": "小鸭子", "color": YELLOW, "size": 50},
    {"name": "小熊猫", "color": BLACK, "size": 65},
    {"name": "小松鼠", "color": ORANGE, "size": 55}
]
current_animal = None
animal_pos = (0, 0)
required_click = ""  # "左键"/"右键"
click_prompt_alpha = 0
click_prompt_fade_speed = 6
interaction_complete = False
feedback_text = ""
feedback_alpha = 0
mouse_hover_animal = False  # 鼠标是否悬停在小动物上
mouse_pos = (0, 0)  # 实时记录鼠标位置

# 第四关：字母下落相关变量
letters = [chr(ord('A') + i) for i in range(26)]  # A-Z 字母表
current_letter = None
letter_pos = (0, 0)
letter_speed = 1.5  # 降低下落速度
letter_size = 90
letter_color = BLUE
letter_fall = False
letter_target_y = screen_height - 280  # 字母目标位置（键盘上方）
current_letter_index = 0
# 字体设置 (添加 fallback 防止崩溃)
try:
    letter_font = pygame.font.SysFont("SimHei", letter_size, bold=True)
    keyboard_font = pygame.font.SysFont("SimHei", 40, bold=True)
    font = pygame.font.SysFont("SimHei", 60, bold=True)
    small_font = pygame.font.SysFont("SimHei", 30)
    big_font = pygame.font.SysFont("SimHei", 80, bold=True)
    prompt_font = pygame.font.SysFont("SimHei", 45, bold=True)
except:
    letter_font = pygame.font.Font(None, letter_size)
    keyboard_font = pygame.font.Font(None, 40)
    font = pygame.font.Font(None, 60)
    small_font = pygame.font.Font(None, 30)
    big_font = pygame.font.Font(None, 80)
    prompt_font = pygame.font.Font(None, 45)
# 字体缓存和获取函数
_font_cache = {}

def get_font(name, size):
    """获取缓存的字体"""
    key = (name, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = pygame.font.SysFont(name, size)
        except:
            _font_cache[key] = pygame.font.Font(None, size)
    return _font_cache[key]

letter_feedback = ""
letter_feedback_alpha = 0
flash_timer = 0
letter_feedback = ""
letter_feedback_alpha = 0
flash_timer = 0

# 第五关：数字下落相关变量
numbers = [i for i in range(10)]  # 0-9 数字
current_number = None
number_pos = (0, 0)
number_size = 120
number_color = RED
number_fall = False  # 数字是否正在下落
number_speed = 2  # 下落速度
number_target_y = screen_height - 280  # 数字目标位置（键盘上方）
number_feedback = ""
number_feedback_alpha = 0
happy_face_alpha = 0  # 笑脸透明度
number_correct_count = 0  # 正确次数
NUMBER_TARGET = LEVEL_5_NUMBER_TARGET  # 目标正确次数

# 第六关：键盘练习相关变量
keyboard_layout = [
    ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],
    ['Z', 'X', 'C', 'V', 'B', 'N', 'M']
]
sixth_grade_letter = None  # 当前目标字母
sixth_grade_letter_x = 0  # 字母 x 坐标
sixth_grade_letter_y = 0  # 字母 y 坐标
sixth_grade_letter_speed = 3  # 下落速度
sixth_grade_letter_color = BLUE  # 字母颜色
sixth_grade_error_timer = 0  # 错误提示计时器
sixth_grade_flowers = []  # 撒花粒子列表
sixth_grade_flower_timer = 0  # 撒花计时器
sixth_grade_flash_frame = 0  # 闪烁帧计数器
SIXTH_GRADE_TARGET = LEVEL_6_KEYBOARD_TARGET # 第六关目标正确次数
sixth_grade_correct_count = 0  # 第六关正确次数

# 第十关：20 以内加法运算相关变量
GRAY = (200, 200, 200)
tenth_grade_num1 = 0  # 第一个加数
tenth_grade_num2 = 0  # 第二个加数
tenth_grade_user_input = ""  # 用户输入的答案
tenth_grade_input_active = False  # 输入框是否激活
tenth_grade_feedback_text = ""  # 反馈文字
tenth_grade_feedback_time = 0  # 反馈计时器
tenth_grade_button_hover = False  # 按钮悬停状态
tenth_grade_feedback_color = BLACK  # 反馈文字颜色
TENTH_GRADE_TARGET = LEVEL_10_MATH_TARGET  # 第十关目标正确次数
tenth_grade_correct_count = 0  # 第十关正确次数

# 第十一关：坦克大战相关变量
TANK_TILE_SIZE = 40  # 坦克格子大小
TANK_SHOOT_COOLDOWN = 20
TANK_ENEMY_SPAWN_INTERVAL = 180
TANK_EXPLOSION_DURATION = 30
tank_game_instance = None  # 坦克游戏实例
tank_level_score = 0  # 坦克关卡独立分数
tank_enemies_destroyed = 0  # 已消灭敌人数

# 第八关：弓箭手射击训练相关变量
EIGHTH_GRADE_TARGET = LEVEL_8_ARCHERY_TARGET  # 第八关目标命中次数
eighth_grade_correct_count = 0  # 第八关命中次数
archer_pos = [100, 0]  # 弓箭手位置（x 固定，y 随鼠标）
archer_dragging = False  # 是否正在拖动弓箭手
arrow_pos = [0, 0]  # 弓箭位置
arrow_flying = False  # 弓箭是否正在飞行
arrow_speed = 5  # 弓箭飞行速度（进一步减慢）
wolf_pos = [screen_width - 150, screen_height // 2]  # 大灰狼位置
wolf_direction = 1  # 大灰狼移动方向（1 向下，-1 向上）
wolf_speed = 3  # 大灰狼移动速度
wolf_size = 80  # 大灰狼大小
shooting_platform_y = screen_height // 2  # 射击台 y 位置
shooting_platform_width = 200  # 射击台宽度（进一步加大）
shooting_platform_height = 40  # 射击台高度（进一步加大）
eighth_grade_feedback = ""  # 反馈文字
eighth_grade_feedback_alpha = 0  # 反馈透明度

# 第九关：贪吃蛇游戏相关变量
CELL_SIZE = 20
GRID_WIDTH = screen_width // CELL_SIZE
GRID_HEIGHT = screen_height // CELL_SIZE
FPS = 6  # 游戏速度（非常慢）
TARGET_LENGTH = LEVEL_9_SNAKE_LENGTH  # 通关长度
ICE_ARROW_INTERVAL_MIN = 5  # 最小冰箭间隔（秒）
ICE_ARROW_INTERVAL_MAX = 6  # 最大冰箭间隔（秒）
FREEZE_DURATION = 3000  # 冻结持续时间（毫秒）

# 贪吃蛇游戏颜色定义
DARK_GREEN = (34, 139, 34)   # 深绿色
LIGHT_PINK = (255, 200, 210)  # 浅粉色
PINK = (255, 182, 193)      # 粉色
GREEN = (144, 238, 144)      # 浅绿色
RED = (255, 100, 100)        # 红色
ORANGE = (255, 165, 0)       # 橙色
YELLOW = (255, 255, 100)     # 黄色
PURPLE = (200, 150, 255)     # 紫色
BLUE = (150, 200, 255)       # 蓝色
ICE_BLUE = (200, 240, 255)   # 冰蓝色
ICE_WHITE = (230, 250, 255)  # 冰白色
BROWN = (139, 90, 43)        # 棕色（障碍物）
LIGHT_BROWN = (181, 130, 70) # 浅棕色

# ====================== 第七关：动物翻翻乐（记忆配对游戏）=====================
# 颜色定义（翻翻乐专用）
FFL_PINK = (255, 154, 162)
FFL_LIGHT_PINK = (255, 183, 178)
FFL_PEACH = (255, 218, 193)
FFL_LIGHT_GREEN = (226, 240, 203)
FFL_MINT = (181, 234, 215)
FFL_GOLD = (255, 215, 0)

# 动物名称列表（8种动物，每种2个，共16张卡片）- 使用文字替代Emoji以兼容Windows 7
FFL_ANIMAL_EMOJIS = ['狗', '猫', '鸟', '鱼', '兔', '马', '猪', '猫头鹰'] * 2

# 翻翻乐卡片类
class MemoryCard:
    def __init__(self, emoji, index, card_width, card_height):
        self.emoji = emoji
        self.index = index
        self.is_flipped = False
        self.is_matched = False
        self.rect = pygame.Rect(0, 0, card_width, card_height)
        self.flip_progress = 0  # 翻转动画进度 0-1
        self.target_flip = 0  # 目标翻转状态 0或1
        self.scale = 1.0  # 缩放效果
    
    def update_position(self, col, row, margin, start_y):
        """更新卡片位置"""
        x = margin + col * (self.rect.width + margin)
        y = start_y + row * (self.rect.height + margin)
        self.rect.x = x
        self.rect.y = y
    
    def flip(self):
        """开始翻转"""
        if not self.is_flipped and not self.is_matched:
            self.target_flip = 1
    
    def unflip(self):
        """开始翻回"""
        if self.is_flipped and not self.is_matched:
            self.target_flip = 0
    
    def update_animation(self):
        """更新翻转动画"""
        speed = 0.15
        if self.flip_progress < self.target_flip:
            self.flip_progress = min(1.0, self.flip_progress + speed)
        elif self.flip_progress > self.target_flip:
            self.flip_progress = max(0.0, self.flip_progress - speed)
        
        # 更新翻转状态
        if self.flip_progress >= 0.5:
            self.is_flipped = True
        else:
            self.is_flipped = False
        
        # 匹配成功的缩放动画
        if self.is_matched:
            self.scale = min(1.1, self.scale + 0.02)
    
    def draw(self, surface):
        """绘制卡片"""
        # 计算缩放后的矩形
        scaled_width = int(self.rect.width * self.scale)
        scaled_height = int(self.rect.height * self.scale)
        offset_x = (self.rect.width - scaled_width) // 2
        offset_y = (self.rect.height - scaled_height) // 2
        
        scaled_rect = pygame.Rect(
            self.rect.x + offset_x,
            self.rect.y + offset_y,
            scaled_width,
            scaled_height
        )
        
        # 根据翻转进度决定显示正面还是背面
        if self.flip_progress < 0.5:
            # 显示背面（爪印图案）
            self.draw_back(surface, scaled_rect)
        else:
            # 显示正面（动物Emoji）
            self.draw_front(surface, scaled_rect)
    
    def draw_back(self, surface, rect):
        """绘制卡片背面（兼容Windows 7）"""
        # 使用纯色背景
        pygame.draw.rect(surface, FFL_PINK, rect)
        
        # 边框
        pygame.draw.rect(surface, FFL_LIGHT_PINK, rect, 5)
        
        # 绘制简单的图案（避免复杂形状）
        center_x = rect.centerx
        center_y = rect.centery
        
        # 绘制一个简单的圆形图案
        pygame.draw.circle(surface, WHITE, (center_x, center_y), min(rect.width, rect.height) // 4)
    
    def draw_front(self, surface, rect):
        """绘制卡片正面（兼容Windows 7）"""
        # 白色背景
        pygame.draw.rect(surface, WHITE, rect)
        
        # 边框
        if self.is_matched:
            border_color = FFL_GOLD
            border_width = 6
        else:
            border_color = FFL_PINK
            border_width = 4
        pygame.draw.rect(surface, border_color, rect, border_width)
        
        # 绘制动物图案（使用简单图形代替文字，确保Windows 7兼容）
        # 根据动物名称绘制不同的简单图形
        animal_index = ["狗", "猫", "鸟", "鱼", "兔", "马", "猪", "猫头鹰"].index(self.emoji)
        
        center_x = rect.centerx
        center_y = rect.centery
        size = min(rect.width, rect.height) // 4
        
        # 根据动物绘制不同形状
        if animal_index == 0:  # 狗
            pygame.draw.circle(surface, BLACK, (center_x, center_y), size)
        elif animal_index == 1:  # 猫
            pygame.draw.polygon(surface, BLACK, [(center_x, center_y-size), 
                                                (center_x-size, center_y+size), 
                                                (center_x+size, center_y+size)])
        elif animal_index == 2:  # 鸟
            pygame.draw.polygon(surface, BLACK, [(center_x, center_y-size), 
                                                (center_x-size, center_y+size), 
                                                (center_x, center_y+size//2),
                                                (center_x+size, center_y+size)])
        elif animal_index == 3:  # 鱼
            pygame.draw.ellipse(surface, BLACK, (center_x-size, center_y-size//2, size*2, size))
        elif animal_index == 4:  # 兔
            pygame.draw.circle(surface, BLACK, (center_x, center_y), size)
            pygame.draw.circle(surface, BLACK, (center_x-size//2, center_y-size), size//3)
            pygame.draw.circle(surface, BLACK, (center_x+size//2, center_y-size), size//3)
        elif animal_index == 5:  # 马
            pygame.draw.rect(surface, BLACK, (center_x-size//2, center_y-size, size, size*2))
        elif animal_index == 6:  # 猪
            pygame.draw.ellipse(surface, BLACK, (center_x-size, center_y-size//2, size*2, size))
            pygame.draw.circle(surface, BLACK, (center_x-size//2, center_y), size//4)
            pygame.draw.circle(surface, BLACK, (center_x+size//2, center_y), size//4)
        else:  # 猫头鹰
            pygame.draw.circle(surface, BLACK, (center_x, center_y), size)
            pygame.draw.circle(surface, WHITE, (center_x-size//3, center_y-size//3), size//4)
            pygame.draw.circle(surface, WHITE, (center_x+size//3, center_y-size//3), size//4)

# 翻翻乐游戏类
class MemoryGame:
    def __init__(self):
        # 计算卡片尺寸（确保最小尺寸）
        grid_cols = 4
        grid_rows = 4
        margin = 15
        
        # 计算卡片尺寸，确保不为负数
        available_width = screen_width - margin * (grid_cols + 1)
        available_height = screen_height - 250 - margin * (grid_rows + 1)
        
        card_width = max(50, available_width // grid_cols)
        card_height = max(60, available_height // grid_rows)
        
        # 打乱动物顺序
        shuffled_emojis = FFL_ANIMAL_EMOJIS.copy()
        random.shuffle(shuffled_emojis)
        
        # 创建卡片
        self.cards = []
        for i, emoji in enumerate(shuffled_emojis):
            card = MemoryCard(emoji, i, card_width, card_height)
            col = i % grid_cols
            row = i // grid_cols
            card.update_position(col, row, margin, 180)
            self.cards.append(card)
        
        # 游戏状态
        self.flipped_cards = []
        self.matched_pairs = 0
        self.score_bonus = 0
        self.start_time = time.time()
        self.elapsed_time = 0
        self.can_flip = True
        self.check_delay = 0
        self.game_won = False
        self.show_win_screen = False
        self.win_animation_time = 0
        self.grid_cols = grid_cols
        self.grid_rows = grid_rows
        self.margin = margin
        self.card_width = card_width
        self.card_height = card_height
        self.continue_button = None
    
    def handle_click(self, pos):
        """处理鼠标点击"""
        if self.game_won or self.show_win_screen:
            return False
        
        # 检查是否可以翻牌
        if not self.can_flip or len(self.flipped_cards) >= 2:
            return False
        
        # 检查点击了哪张卡片
        for card in self.cards:
            if card.rect.collidepoint(pos) and not card.is_flipped and not card.is_matched:
                card.flip()
                self.flipped_cards.append(card)
                
                # 如果翻了两张，准备检查
                if len(self.flipped_cards) == 2:
                    self.can_flip = False
                    self.check_delay = 800  # 800毫秒后检查
                
                return True
        
        return False
    
    def update(self):
        """更新游戏状态"""
        dt = clock.get_time()
        
        # 更新卡片动画
        for card in self.cards:
            card.update_animation()
        
        # 检查配对的延迟
        if not self.can_flip and len(self.flipped_cards) == 2:
            self.check_delay -= dt
            if self.check_delay <= 0:
                self.check_match()
        
        # 更新时间
        self.elapsed_time = time.time() - self.start_time
        
        # 胜利动画
        if self.show_win_screen:
            self.win_animation_time += dt
    
    def check_match(self):
        """检查两张卡片是否匹配"""
        if len(self.flipped_cards) != 2:
            self.can_flip = True
            return
        
        card1, card2 = self.flipped_cards
        
        if card1.emoji == card2.emoji:
            # 匹配成功
            card1.is_matched = True
            card2.is_matched = True
            card1.target_flip = 1
            card2.target_flip = 1
            self.matched_pairs += 1
            self.score_bonus += 10
            
            # 检查是否获胜
            if self.matched_pairs == len(FFL_ANIMAL_EMOJIS) // 2:
                self.game_won = True
                # 延迟显示胜利界面
                pygame.time.set_timer(pygame.USEREVENT + 1, 1000)
        else:
            # 匹配失败
            card1.unflip()
            card2.unflip()
        
        self.flipped_cards = []
        self.can_flip = True
    
    def draw(self, surface):
        """绘制游戏画面（背景已在主循环中填充）"""
        # 绘制标题（兼容Windows 7，不使用Emoji）
        title_font = None
        for font_name in ["SimHei", "Microsoft YaHei", "Arial"]:
            try:
                title_font = pygame.font.SysFont(font_name, 60, bold=True)
                break
            except:
                continue
        if title_font is None:
            title_font = pygame.font.Font(None, 60)
        
        info_font = None
        for font_name in ["SimHei", "Microsoft YaHei", "Arial"]:
            try:
                info_font = pygame.font.SysFont(font_name, 30)
                break
            except:
                continue
        if info_font is None:
            info_font = pygame.font.Font(None, 30)
        
        small_font = None
        for font_name in ["SimHei", "Microsoft YaHei", "Arial"]:
            try:
                small_font = pygame.font.SysFont(font_name, 24)
                break
            except:
                continue
        if small_font is None:
            small_font = pygame.font.Font(None, 24)
        
        # 标题不使用Emoji，避免Windows 7显示问题
        title_text = title_font.render("动物翻翻乐", True, FFL_PINK)
        title_rect = title_text.get_rect(center=(screen_width // 2, 40))
        surface.blit(title_text, title_rect)
        
        subtitle_text = small_font.render("找到相同的小动物，配对成功赢大奖！", True, BLACK)
        subtitle_rect = subtitle_text.get_rect(center=(screen_width // 2, 80))
        surface.blit(subtitle_text, subtitle_rect)
        
        # 绘制信息栏背景（兼容旧版Pygame，不使用border_radius和set_alpha）
        # 使用半透明颜色直接填充
        info_bg_color = (255, 255, 255)  # 白色背景
        pygame.draw.rect(surface, info_bg_color, (20, 110, screen_width - 40, 50))
        pygame.draw.rect(surface, FFL_PINK, (20, 110, screen_width - 40, 50), 3)
        
        # 绘制时间（不使用Emoji，兼容Windows 7）
        minutes = int(self.elapsed_time) // 60
        secs = int(self.elapsed_time) % 60
        time_str = f"时间: {minutes:02d}:{secs:02d}"
        time_text = info_font.render(time_str, True, BLACK)
        surface.blit(time_text, (40, 118))
        
        # 绘制分数（不使用Emoji，兼容Windows 7）
        score_str = f"得分: {self.score_bonus}"
        score_text = info_font.render(score_str, True, BLACK)
        screen_center_x = screen_width // 2
        surface.blit(score_text, (screen_center_x - 80, 118))
        
        # 绘制重新开始按钮（兼容旧版Pygame，不使用border_radius）
        restart_rect = pygame.Rect(screen_width - 180, 115, 140, 40)
        pygame.draw.rect(surface, FFL_PEACH, restart_rect)
        pygame.draw.rect(surface, FFL_PINK, restart_rect, 2)
        restart_text = small_font.render("重新开始", True, BLACK)
        restart_text_rect = restart_text.get_rect(center=restart_rect.center)
        surface.blit(restart_text, restart_text_rect)
        
        # 绘制提示
        hint_text = small_font.render(f"已配对: {self.matched_pairs}/{len(FFL_ANIMAL_EMOJIS) // 2}", True, BLACK)
        surface.blit(hint_text, (40, 170))
        
        # 绘制卡片
        for card in self.cards:
            card.draw(surface)
        
        # 绘制胜利界面
        if self.show_win_screen:
            self.draw_win_screen(surface, title_font, info_font, small_font)
    
    def draw_win_screen(self, surface, title_font, info_font, small_font):
        """绘制胜利界面（兼容Windows 7）"""
        # 使用深色背景替代半透明遮罩（兼容旧版Pygame）
        pygame.draw.rect(surface, (50, 50, 50), (0, 0, screen_width, screen_height))
        
        # 胜利弹窗背景（兼容旧版Pygame，不使用border_radius）
        popup_width = 500
        popup_height = 350
        popup_x = (screen_width - popup_width) // 2
        popup_y = (screen_height - popup_height) // 2
        
        pygame.draw.rect(surface, WHITE, (popup_x, popup_y, popup_width, popup_height))
        pygame.draw.rect(surface, FFL_GOLD, (popup_x, popup_y, popup_width, popup_height), 5)
        
        # 胜利文字（不使用Emoji，兼容Windows 7）
        win_text = title_font.render("恭喜通关！", True, FFL_PINK)
        win_rect = win_text.get_rect(center=(screen_width // 2, popup_y + 100))
        surface.blit(win_text, win_rect)
        
        congrats_text = info_font.render("你成功配对了所有动物！", True, BLACK)
        congrats_rect = congrats_text.get_rect(center=(screen_width // 2, popup_y + 170))
        surface.blit(congrats_text, congrats_rect)
        
        # 统计信息
        minutes = int(self.elapsed_time) // 60
        secs = int(self.elapsed_time) % 60
        stats_text = info_font.render(
            f"用时: {minutes:02d}:{secs:02d} | 得分: {self.score_bonus}",
            True, BLACK
        )
        stats_rect = stats_text.get_rect(center=(screen_width // 2, popup_y + 210))
        surface.blit(stats_text, stats_rect)
        
        # 继续按钮（兼容旧版Pygame，不使用border_radius）
        button_rect = pygame.Rect(
            screen_width // 2 - 100,
            popup_y + 250,
            200,
            50
        )
        pygame.draw.rect(surface, FFL_PINK, button_rect)
        pygame.draw.rect(surface, FFL_LIGHT_PINK, button_rect, 3)
        button_text = info_font.render("继续", True, WHITE)
        button_text_rect = button_text.get_rect(center=button_rect.center)
        surface.blit(button_text, button_text_rect)
        
        # 保存按钮位置用于点击检测
        self.continue_button = button_rect
    
    def handle_restart_click(self, pos):
        """处理重新开始按钮点击"""
        restart_rect = pygame.Rect(screen_width - 180, 115, 140, 40)
        if restart_rect.collidepoint(pos):
            self.__init__()
            return True
        
        # 如果在胜利界面，检查继续按钮
        if self.show_win_screen:
            if hasattr(self, 'continue_button') and self.continue_button and self.continue_button.collidepoint(pos):
                return True  # 返回True表示可以进入下一关
        
        return False



class Snake:
    def __init__(self, start_pos=None, length=3, color=DARK_GREEN):
        self.reset(start_pos, length, color)
    
    def reset(self, start_pos=None, length=3, color=DARK_GREEN):
        """重置蛇的状态"""
        if start_pos:
            start_x, start_y = start_pos
        else:
            start_x = GRID_WIDTH // 2
            start_y = GRID_HEIGHT // 2
        
        self.body = [(start_x - i, start_y) for i in range(length)]
        self.direction = (1, 0)  # 当前移动方向
        self.grow = False
        self.frozen = False
        self.freeze_end_time = 0
        self.blocked_timer = 0  # 阻挡提示计时器
        self.color = color
    
    def move(self, obstacles):
        """移动蛇"""
        if self.frozen and pygame.time.get_ticks() < self.freeze_end_time:
            return False  # 被冻结，不能移动
        
        self.frozen = False  # 解冻
        
        # 使用当前方向计算新头部位置
        head_x, head_y = self.body[0]
        dir_x, dir_y = self.direction
        new_head = (head_x + dir_x, head_y + dir_y)
        
        # 穿墙处理：从另一边出来
        if new_head[0] < 0:
            new_head = (GRID_WIDTH - 1, new_head[1])
        elif new_head[0] >= GRID_WIDTH:
            new_head = (0, new_head[1])
        elif new_head[1] < 0:
            new_head = (new_head[0], GRID_HEIGHT - 1)
        elif new_head[1] >= GRID_HEIGHT:
            new_head = (new_head[0], 0)
        
        # 检查是否撞到障碍物或自己
        if new_head in obstacles or new_head in self.body[1:]:
            self.blocked_timer = 20  # 显示阻挡提示 20 帧（约 0.4 秒）
            # 不移动，等待下一帧（玩家可能改变方向）
            return False
        
        self.body.insert(0, new_head)
        
        if not self.grow:
            self.body.pop()
        else:
            self.grow = False
        
        return True
    
    def change_direction(self, new_direction):
        """改变方向（不能直接反向）"""
        if self.frozen:
            return
        
        dir_x, dir_y = self.direction
        new_x, new_y = new_direction
        
        # 防止直接反向
        if (new_x, new_y) != (-dir_x, -dir_y):
            self.direction = (new_x, new_y)
    
    def check_collision(self, obstacles):
        """检查碰撞（只检查是否撞到自己）"""
        head = self.body[0]
        
        # 撞自己
        if head in self.body[1:]:
            return True
        
        return False
    
    def freeze(self):
        """冻结蛇"""
        self.frozen = True
        self.freeze_end_time = pygame.time.get_ticks() + FREEZE_DURATION
    
    def draw(self, surface):
        """绘制蛇"""
        for i, segment in enumerate(self.body):
            x = segment[0] * CELL_SIZE
            y = segment[1] * CELL_SIZE
            
            # 蛇头颜色更深，身体渐变
            if i == 0:
                color = self.color  # 蛇头
            else:
                # 身体颜色渐变
                ratio = i / len(self.body)
                base_color = self.color
                darker_color = tuple(max(0, c - 80) for c in base_color)
                color = (
                    int(base_color[0] * (1 - ratio) + darker_color[0] * ratio),
                    int(base_color[1] * (1 - ratio) + darker_color[1] * ratio),
                    int(base_color[2] * (1 - ratio) + darker_color[2] * ratio)
                )
            
            # 绘制圆形身体段
            center_x = x + CELL_SIZE // 2
            center_y = y + CELL_SIZE // 2
            radius = CELL_SIZE // 2 - 1
            
            pygame.draw.circle(surface, color, (center_x, center_y), radius)
            
            # 蛇头画眼睛
            if i == 0:
                # 眼白
                eye_offset_x = self.direction[0] * 3
                eye_offset_y = self.direction[1] * 3
                
                # 根据方向调整眼睛位置
                if self.direction == (1, 0):  # 向右
                    left_eye = (center_x + 4, center_y - 5)
                    right_eye = (center_x + 4, center_y + 5)
                elif self.direction == (-1, 0):  # 向左
                    left_eye = (center_x - 4, center_y - 5)
                    right_eye = (center_x - 4, center_y + 5)
                elif self.direction == (0, -1):  # 向上
                    left_eye = (center_x - 5, center_y - 4)
                    right_eye = (center_x + 5, center_y - 4)
                else:  # 向下
                    left_eye = (center_x - 5, center_y + 4)
                    right_eye = (center_x + 5, center_y + 4)
                
                pygame.draw.circle(surface, WHITE, left_eye, 4)
                pygame.draw.circle(surface, WHITE, right_eye, 4)
                pygame.draw.circle(surface, BLACK, left_eye, 2)
                pygame.draw.circle(surface, BLACK, right_eye, 2)
                
                # 腮红
                blush_offset_x = self.direction[0] * 2
                blush_offset_y = self.direction[1] * 2
                pygame.draw.circle(surface, PINK, (center_x - 3, center_y), 3)
                pygame.draw.circle(surface, PINK, (center_x + 3, center_y), 3)
            
            # 如果被冻结，画冰晶效果
            if self.frozen and i == 0:
                pygame.draw.circle(surface, ICE_WHITE, (center_x, center_y), radius - 2, 2)

# ... existing code ...


# ... existing code ...

class AISnake:
    """AI控制的蛇"""
    def __init__(self, start_pos, length, color):
        self.start_pos = start_pos  # 保存起始位置用于复活
        self.body = [(start_pos[0] - i, start_pos[1]) for i in range(length)]
        self.direction = (random.choice([-1, 1]), 0)
        self.color = color
        self.move_timer = 0
        self.move_interval = 300  # AI蛇移动间隔（与玩家蛇相同，初始为300ms）
        self.stuck_timer = 0  # 被困计时器
        self.stuck_threshold = 3000  # 3秒不动就认为被困
    
    def reset(self):
        """重置AI蛇到起始位置"""
        self.body = [(self.start_pos[0] - i, self.start_pos[1]) for i in range(len(self.body))]
        self.direction = (random.choice([-1, 1]), 0)
        self.stuck_timer = 0
    
    def update(self, obstacles, player_snake_body, other_ai_snakes, current_move_interval):
        """更新AI蛇状态"""
        current_time = pygame.time.get_ticks()
        
        # 使用当前玩家蛇的移动间隔，保持速度同步
        self.move_interval = current_move_interval
        
        if current_time - self.move_timer < self.move_interval:
            return
        
        old_head = self.body[0]
        
        # AI决策：随机改变方向或保持
        if random.random() < 0.3:  # 30%概率改变方向
            possible_directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
            # 排除反方向
            opposite = (-self.direction[0], -self.direction[1])
            possible_directions = [d for d in possible_directions if d != opposite]
            
            # 选择安全方向
            safe_directions = []
            for direction in possible_directions:
                head_x, head_y = self.body[0]
                new_head = (head_x + direction[0], head_y + direction[1])
                
                # 穿墙处理
                if new_head[0] < 0:
                    new_head = (GRID_WIDTH - 1, new_head[1])
                elif new_head[0] >= GRID_WIDTH:
                    new_head = (0, new_head[1])
                elif new_head[1] < 0:
                    new_head = (new_head[0], GRID_HEIGHT - 1)
                elif new_head[1] >= GRID_HEIGHT:
                    new_head = (new_head[0], 0)
                
                # 检查是否安全
                if (new_head not in obstacles and 
                    new_head not in self.body[1:] and
                    new_head not in player_snake_body and
                    all(new_head not in ai.body for ai in other_ai_snakes)):
                    safe_directions.append(direction)
            
            if safe_directions:
                self.direction = random.choice(safe_directions)
        
        # 移动
        head_x, head_y = self.body[0]
        dir_x, dir_y = self.direction
        new_head = (head_x + dir_x, head_y + dir_y)
        
        # 穿墙处理
        if new_head[0] < 0:
            new_head = (GRID_WIDTH - 1, new_head[1])
        elif new_head[0] >= GRID_WIDTH:
            new_head = (0, new_head[1])
        elif new_head[1] < 0:
            new_head = (new_head[0], GRID_HEIGHT - 1)
        elif new_head[1] >= GRID_HEIGHT:
            new_head = (new_head[0], 0)
        
        # 检查碰撞
        if (new_head not in obstacles and 
            new_head not in self.body[1:] and
            new_head not in player_snake_body and
            all(new_head not in ai.body for ai in other_ai_snakes)):
            self.body.insert(0, new_head)
            self.body.pop()
            self.stuck_timer = 0  # 成功移动，重置被困计时器
        else:
            # 无法移动，增加被困时间
            self.stuck_timer += self.move_interval
            
            # 如果被困超过阈值，复活
            if self.stuck_timer >= self.stuck_threshold:
                self.reset()
    
    def draw(self, surface):
        """绘制AI蛇"""
        for i, segment in enumerate(self.body):
            x = segment[0] * CELL_SIZE
            y = segment[1] * CELL_SIZE
            
            if i == 0:
                color = self.color
            else:
                ratio = i / len(self.body)
                base_color = self.color
                darker_color = tuple(max(0, c - 60) for c in base_color)
                color = (
                    int(base_color[0] * (1 - ratio) + darker_color[0] * ratio),
                    int(base_color[1] * (1 - ratio) + darker_color[1] * ratio),
                    int(base_color[2] * (1 - ratio) + darker_color[2] * ratio)
                )
            
            center_x = x + CELL_SIZE // 2
            center_y = y + CELL_SIZE // 2
            radius = CELL_SIZE // 2 - 1
            
            pygame.draw.circle(surface, color, (center_x, center_y), radius)
            
            # 蛇头画眼睛
            if i == 0:
                if self.direction == (1, 0):
                    left_eye = (center_x + 4, center_y - 5)
                    right_eye = (center_x + 4, center_y + 5)
                elif self.direction == (-1, 0):
                    left_eye = (center_x - 4, center_y - 5)
                    right_eye = (center_x - 4, center_y + 5)
                elif self.direction == (0, -1):
                    left_eye = (center_x - 5, center_y - 4)
                    right_eye = (center_x + 5, center_y - 4)
                else:
                    left_eye = (center_x - 5, center_y + 4)
                    right_eye = (center_x + 5, center_y + 4)
                
                pygame.draw.circle(surface, WHITE, left_eye, 4)
                pygame.draw.circle(surface, WHITE, right_eye, 4)
                pygame.draw.circle(surface, BLACK, left_eye, 2)
                pygame.draw.circle(surface, BLACK, right_eye, 2)

# ... existing code ...

class SnakeGame:
    def __init__(self, current_score):
        self.snake = Snake()
        self.fruit = Fruit()
        self.ice_arrow = IceArrow()
        self.obstacles = Obstacle()
        self.score = current_score  # 使用传入的当前分数
        self.game_over = False
        self.win = False
        self.last_ice_arrow_time = pygame.time.get_ticks()
        self.next_ice_arrow_delay = random.uniform(ICE_ARROW_INTERVAL_MIN, ICE_ARROW_INTERVAL_MAX) * 1000
        
        # 帧率控制
        self.last_move_time = pygame.time.get_ticks()
        self.move_interval = 300  # 移动间隔（毫秒），值越大速度越慢（初速度调快）
        
        # 水果计数器
        self.fruit_eaten = 0  # 记录吃到的水果数量
        
        # AI蛇 - 4条不同颜色的AI蛇
        ai1_start = (GRID_WIDTH // 4, GRID_HEIGHT // 4)
        ai2_start = (GRID_WIDTH * 3 // 4, GRID_HEIGHT * 3 // 4)
        ai3_start = (GRID_WIDTH // 4, GRID_HEIGHT * 3 // 4)
        ai4_start = (GRID_WIDTH * 3 // 4, GRID_HEIGHT // 4)
        
        self.ai_snake_1 = AISnake(ai1_start, 10, PURPLE)   # 紫色AI蛇，长度10
        self.ai_snake_2 = AISnake(ai2_start, 15, ORANGE)   # 橙色AI蛇，长度15
        self.ai_snake_3 = AISnake(ai3_start, 12, BLUE)     # 蓝色AI蛇，长度12
        self.ai_snake_4 = AISnake(ai4_start, 8, RED)       # 红色AI蛇，长度8
        self.ai_snakes = [self.ai_snake_1, self.ai_snake_2, self.ai_snake_3, self.ai_snake_4]
        
        # 受伤冷却系统
        self.hurt_cooldown = 0  # 受伤冷却计时器（毫秒）
        self.body_loss_cooldown = 0  # 身体损失冷却计时器（毫秒）
        self.HURT_COOLDOWN_TIME = 2000  # 2秒冷却
        
        # 生成障碍物
        self.obstacles.generate(15, self.snake.body)
        
        # 确保水果不生成在障碍物上
        self.fruit.spawn(self.obstacles.positions, self.snake.body)
    
    def handle_events(self, event):
        """处理事件"""
        if event.type == pygame.KEYDOWN:
            # R键重新开始游戏（任何时候都可以按）
            if event.key == pygame.K_r:
                self.__init__(self.score)  # 重新开始
            elif event.key == pygame.K_UP or event.key == pygame.K_w:
                self.snake.change_direction((0, -1))
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                self.snake.change_direction((0, 1))
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                self.snake.change_direction((-1, 0))
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                self.snake.change_direction((1, 0))
    
    # ... existing code ...

    def update(self):
        """更新游戏状态"""
        if self.game_over or self.win:
            return
        
        current_time = pygame.time.get_ticks()
        
        # 更新冷却计时器
        if self.hurt_cooldown > 0:
            self.hurt_cooldown -= (1000 / FPS)
        if self.body_loss_cooldown > 0:
            self.body_loss_cooldown -= (1000 / FPS)
        
        # 控制蛇的移动速度
        if current_time - self.last_move_time > self.move_interval:
            # 移动蛇（传入障碍物信息）
            moved = self.snake.move(self.obstacles.positions)
            self.last_move_time = current_time
            
            # 检查是否撞到自己（游戏结束）
            if self.snake.check_collision(self.obstacles.positions):
                self.game_over = True
                return
            
            # 检查是否吃到水果
            if self.snake.body[0] == self.fruit.position:
                self.snake.grow = True
                self.score += 5  # 每吃一个食物+5分
                self.fruit_eaten += 1  # 增加水果计数器
                
                # 每吃一个水果，速度调快一点（最小间隔为 100 毫秒，最多吃到12个水果后停止提速）
                if self.move_interval > 100 and self.fruit_eaten <= 12:
                    self.move_interval -= 20  # 每次减少 20 毫秒
                
                # 生成新水果
                self.fruit.spawn(self.obstacles.positions, self.snake.body)
            
            # 检查是否通关
            if len(self.snake.body) >= TARGET_LENGTH:
                self.win = True
                return
            
            # 更新AI蛇（在相同的时间间隔内移动，保持速度同步）
            for ai_snake in self.ai_snakes:
                other_ais = [ai for ai in self.ai_snakes if ai != ai_snake]
                ai_snake.update(self.obstacles.positions, self.snake.body, other_ais, self.move_interval)
        
        # 检查玩家蛇与AI蛇的碰撞
        current_time = pygame.time.get_ticks()
        for ai_snake in self.ai_snakes:
            if self.snake.body[0] in ai_snake.body:
                # 检查是否在冷却时间内
                can_hurt = current_time >= self.hurt_cooldown
                can_lose_body = current_time >= self.body_loss_cooldown
                
                if can_hurt:
                    self.score = max(0, self.score - 1)  # 减1分，最低0分
                    self.hurt_cooldown = current_time + self.HURT_COOLDOWN_TIME  # 设置2秒冷却
                
                if can_lose_body and len(self.snake.body) > 3:
                    self.snake.body.pop()  # 减去一个身体节
                    self.body_loss_cooldown = current_time + self.HURT_COOLDOWN_TIME  # 设置2秒冷却
        
        # 更新冰箭
        if not self.ice_arrow.active and current_time - self.last_ice_arrow_time > self.next_ice_arrow_delay:
            self.ice_arrow.spawn()
            self.last_ice_arrow_time = current_time
            self.next_ice_arrow_delay = random.uniform(ICE_ARROW_INTERVAL_MIN, ICE_ARROW_INTERVAL_MAX) * 1000
        
        self.ice_arrow.update()
        
        # 检查冰箭是否击中蛇
        if self.ice_arrow.check_collision(self.snake):
            self.snake.freeze()
            self.ice_arrow.active = False

# ... existing code ...

    def draw(self, surface):
        """绘制游戏画面"""
        # 背景
        surface.fill((240, 255, 240))  # 淡绿色背景
        
        # 绘制网格线（淡淡的）
        for x in range(0, screen_width, CELL_SIZE):
            pygame.draw.line(surface, (220, 240, 220), (x, 0), (x, screen_height))
        for y in range(0, screen_height, CELL_SIZE):
            pygame.draw.line(surface, (220, 240, 220), (0, y), (screen_width, y))
        
        # 绘制障碍物
        self.obstacles.draw(surface)
        
        # 绘制水果
        self.fruit.draw(surface)
        
        # 绘制冰箭
        self.ice_arrow.draw(surface)
        
        # 绘制AI蛇
        for ai_snake in self.ai_snakes:
            ai_snake.draw(surface)
        
        # 绘制蛇
        self.snake.draw(surface)
        
        # 绘制 UI
        self.draw_ui(surface)
        
        # 游戏结束或胜利画面
        if self.game_over:
            self.draw_game_over(surface)
        elif self.win:
            self.draw_win(surface)
    
    def draw_ui(self, surface):
        """绘制 UI 信息"""
        # 分数（半透明背景）
        score_text = font.render(f"分数：{self.score}", True, BLACK)
        
        # 创建半透明背景
        score_bg = pygame.Surface((score_text.get_width() + 20, score_text.get_height() + 10))
        score_bg.set_alpha(150)  # 设置透明度（0-255，越小越透明）
        score_bg.fill(WHITE)
        surface.blit(score_bg, (5, 5))
        surface.blit(score_text, (10, 10))
        
        # 蛇的长度（半透明背景）
        length_text = font.render(f"长度：{len(self.snake.body)}/{TARGET_LENGTH}", True, BLACK)
        length_bg = pygame.Surface((length_text.get_width() + 20, length_text.get_height() + 10))
        length_bg.set_alpha(150)
        length_bg.fill(WHITE)
        surface.blit(length_bg, (5, 45))
        surface.blit(length_text, (10, 50))
        
        # 进度条
        progress_width = 200
        progress_height = 20
        progress_x = screen_width - progress_width - 10
        progress_y = 30
        
        # 背景
        pygame.draw.rect(surface, LIGHT_PINK, (progress_x, progress_y, progress_width, progress_height), border_radius=10)
        
        # 进度
        progress = min(len(self.snake.body) / TARGET_LENGTH, 1.0)
        filled_width = int(progress_width * progress)
        pygame.draw.rect(surface, GREEN, (progress_x, progress_y, filled_width, progress_height), border_radius=10)
        
        # 边框
        pygame.draw.rect(surface, PINK, (progress_x, progress_y, progress_width, progress_height), 2, border_radius=10)
        
        # 冻结状态
        if self.snake.frozen:
            remaining = max(0, (self.snake.freeze_end_time - pygame.time.get_ticks()) / 1000)
            freeze_text = font.render(f"❄️ 冻结：{remaining:.1f}s", True, BLUE)
            surface.blit(freeze_text, (screen_width // 2 - 80, 10))
        
        # 阻挡提示
        if self.snake.blocked_timer > 0:
            block_text = font.render("⚠️ 撞到障碍物！", True, ORANGE)
            text_rect = block_text.get_rect(center=(screen_width // 2, 80))
            surface.blit(block_text, text_rect)
            self.snake.blocked_timer -= 1
        
        # 受伤冷却提示
        current_time = pygame.time.get_ticks()
        if self.hurt_cooldown > current_time:
            remaining = (self.hurt_cooldown - current_time) / 1000
            hurt_text = small_font.render(f"受伤冷却：{remaining:.1f}s", True, RED)
            surface.blit(hurt_text, (screen_width // 2 - 80, screen_height - 60))
        
        # 提示
        hint_text = small_font.render("方向键/WASD 移动 | R 重新开始", True, (100, 100, 100))
        surface.blit(hint_text, (screen_width // 2 - 180, screen_height - 30))
    
    def draw_game_over(self, surface):
        """绘制游戏结束画面"""
        overlay = pygame.Surface((screen_width, screen_height))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        surface.blit(overlay, (0, 0))
        
        game_over_text = big_font.render("游戏结束!", True, RED)
        text_rect = game_over_text.get_rect(center=(screen_width // 2, screen_height // 2 - 50))
        surface.blit(game_over_text, text_rect)
        
        restart_text = font.render("按 R 重新开始", True, WHITE)
        restart_rect = restart_text.get_rect(center=(screen_width // 2, screen_height // 2 + 20))
        surface.blit(restart_text, restart_rect)
        
        final_score_text = font.render(f"最终分数：{self.score}", True, YELLOW)
        score_rect = final_score_text.get_rect(center=(screen_width // 2, screen_height // 2 + 70))
        surface.blit(final_score_text, score_rect)
        
        length_text = font.render(f"蛇的长度：{len(self.snake.body)}", True, GREEN)
        length_rect = length_text.get_rect(center=(screen_width // 2, screen_height // 2 + 120))
        surface.blit(length_text, length_rect)
    
    def draw_win(self, surface):
        """绘制胜利画面"""
        overlay = pygame.Surface((screen_width, screen_height))
        overlay.set_alpha(180)
        overlay.fill((255, 215, 0))
        surface.blit(overlay, (0, 0))
        
        win_text = big_font.render("🎉 恭喜通关！🎉", True, DARK_GREEN)
        text_rect = win_text.get_rect(center=(screen_width // 2, screen_height // 2 - 80))
        surface.blit(win_text, text_rect)
        
        congrats_text = font.render("你成功培养了贪吃蛇!", True, BLACK)
        congrats_rect = congrats_text.get_rect(center=(screen_width // 2, screen_height // 2))
        surface.blit(congrats_text, congrats_rect)
        
        final_score_text = font.render(f"最终分数：{self.score}", True, BLACK)
        score_rect = final_score_text.get_rect(center=(screen_width // 2, screen_height // 2 + 60))
        surface.blit(final_score_text, score_rect)
        
        restart_text = font.render("按 R 再玩一次", True, BLACK)
        restart_rect = restart_text.get_rect(center=(screen_width // 2, screen_height // 2 + 120))
        surface.blit(restart_text, restart_rect)

# ... existing code ...

# ==================== 第十一关：坦克大战 ====================
# 坦克方向常量
TANK_UP = 0
TANK_RIGHT = 1
TANK_DOWN = 2
TANK_LEFT = 3

# 坦克颜色
TANK_BLACK = (0, 0, 0)
TANK_WHITE = (255, 255, 255)
TANK_GRAY = (128, 128, 128)
TANK_DARK_GRAY = (64, 64, 64)
TANK_GREEN = (34, 139, 34)
TANK_BROWN = (139, 69, 19)
TANK_YELLOW = (255, 215, 0)
TANK_RED = (220, 20, 60)
TANK_BLUE = (70, 130, 180)
TANK_ORANGE = (255, 140, 0)
TANK_LIGHT_GREEN = (144, 238, 144)
TANK_STEEL_COLOR = (192, 192, 192)
TANK_BRICK_COLOR = (205, 133, 63)
TANK_WATER_COLOR = (65, 105, 225)
TANK_BASE_COLOR = (255, 215, 0)
TANK_DARK_RED = (139, 0, 0)

class TankBullet:
    """坦克子弹类"""
    def __init__(self, x, y, direction, is_player=True):
        self.x = x
        self.y = y
        self.direction = direction
        self.speed = 4
        self.is_player = is_player
        self.width = 6
        self.height = 6
        self.active = True
    
    def update(self):
        if self.direction == TANK_UP:
            self.y -= self.speed
        elif self.direction == TANK_RIGHT:
            self.x += self.speed
        elif self.direction == TANK_DOWN:
            self.y += self.speed
        elif self.direction == TANK_LEFT:
            self.x -= self.speed
        
        if self.x < 0 or self.x > screen_width or self.y < 0 or self.y > screen_height:
            self.active = False
    
    def draw(self, screen):
        if self.active:
            color = TANK_YELLOW if self.is_player else TANK_RED
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), 4)
            pygame.draw.circle(screen, TANK_WHITE, (int(self.x), int(self.y)), 2)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.width//2, self.y - self.height//2, 
                          self.width, self.height)

class TankClass:
    """坦克类"""
    def __init__(self, x, y, is_player=True):
        self.x = x
        self.y = y
        self.direction = TANK_UP
        self.speed = 3 if is_player else 2
        self.is_player = is_player
        self.color = TANK_GREEN if is_player else TANK_RED
        self.alive = True
        self.shoot_cooldown = 0
        self.bullets = []
        
        if is_player:
            self.max_lives = 3
            self.lives = 3
            self.max_hp = 3
            self.hp = 3
        else:
            self.max_lives = 1
            self.lives = 1
            self.max_hp = 1
            self.hp = 1
    
    def take_damage(self):
        if self.is_player:
            self.hp -= 1
            if self.hp <= 0:
                self.lives -= 1
                if self.lives > 0:
                    self.hp = self.max_hp
                    return 'respawn'
                else:
                    return 'dead'
            return 'hit'
        else:
            return 'dead'
    
    def move(self, direction, walls, other_tanks):
        old_x, old_y = self.x, self.y
        self.direction = direction
        
        if direction == TANK_UP:
            self.y -= self.speed
        elif direction == TANK_RIGHT:
            self.x += self.speed
        elif direction == TANK_DOWN:
            self.y += self.speed
        elif direction == TANK_LEFT:
            self.x -= self.speed
        
        self.x = max(0, min(screen_width - TANK_TILE_SIZE, self.x))
        self.y = max(0, min(screen_height - TANK_TILE_SIZE, self.y))
        
        tank_rect = pygame.Rect(self.x, self.y, TANK_TILE_SIZE, TANK_TILE_SIZE)
        
        for wall in walls:
            if wall['type'] == 'water':
                if tank_rect.colliderect(wall['rect']):
                    self.x, self.y = old_x, old_y
                    return
            else:
                if tank_rect.colliderect(wall['rect']):
                    self.x, self.y = old_x, old_y
                    return
        
        for tank in other_tanks:
            if tank != self and tank.alive:
                other_rect = pygame.Rect(tank.x, tank.y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                if tank_rect.colliderect(other_rect):
                    self.x, self.y = old_x, old_y
                    return
    
    def shoot(self):
        if self.shoot_cooldown <= 0:
            center_x = self.x + TANK_TILE_SIZE // 2
            center_y = self.y + TANK_TILE_SIZE // 2
            barrel_length = 22
            
            if self.direction == TANK_UP:
                bullet_x = center_x
                bullet_y = center_y - barrel_length
            elif self.direction == TANK_RIGHT:
                bullet_x = center_x + barrel_length
                bullet_y = center_y
            elif self.direction == TANK_DOWN:
                bullet_x = center_x
                bullet_y = center_y + barrel_length
            else:
                bullet_x = center_x - barrel_length
                bullet_y = center_y
            
            bullet = TankBullet(bullet_x, bullet_y, self.direction, self.is_player)
            self.bullets.append(bullet)
            self.shoot_cooldown = TANK_SHOOT_COOLDOWN
            return bullet
        return None
    
    def update(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        
        for bullet in self.bullets:
            bullet.update()
        self.bullets = [b for b in self.bullets if b.active]
    
    def draw(self, screen):
        if self.alive:
            self._draw_tank_body(screen)
        for bullet in self.bullets:
            bullet.draw(screen)
    
    def _draw_tank_body(self, screen):
        tank_width = 36
        tank_height = 36
        offset_x = (TANK_TILE_SIZE - tank_width) // 2
        offset_y = (TANK_TILE_SIZE - tank_height) // 2
        draw_x = self.x + offset_x
        draw_y = self.y + offset_y
        
        track_color = TANK_DARK_GRAY if not self.is_player else (50, 50, 50)
        if self.direction in [TANK_UP, TANK_DOWN]:
            pygame.draw.rect(screen, track_color, (draw_x, draw_y, 8, tank_height))
            pygame.draw.rect(screen, track_color, (draw_x + tank_width - 8, draw_y, 8, tank_height))
            for i in range(0, tank_height, 6):
                pygame.draw.line(screen, TANK_BLACK, (draw_x + 2, draw_y + i), (draw_x + 6, draw_y + i), 2)
                pygame.draw.line(screen, TANK_BLACK, (draw_x + tank_width - 6, draw_y + i), (draw_x + tank_width - 2, draw_y + i), 2)
        else:
            pygame.draw.rect(screen, track_color, (draw_x, draw_y, tank_width, 8))
            pygame.draw.rect(screen, track_color, (draw_x, draw_y + tank_height - 8, tank_width, 8))
            for i in range(0, tank_width, 6):
                pygame.draw.line(screen, TANK_BLACK, (draw_x + i, draw_y + 2), (draw_x + i, draw_y + 6), 2)
                pygame.draw.line(screen, TANK_BLACK, (draw_x + i, draw_y + tank_height - 6), (draw_x + i, draw_y + tank_height - 2), 2)
        
        body_rect = pygame.Rect(draw_x + 8, draw_y + 8, tank_width - 16, tank_height - 16)
        pygame.draw.rect(screen, self.color, body_rect)
        pygame.draw.rect(screen, TANK_BLACK, body_rect, 2)
        
        highlight_rect = pygame.Rect(draw_x + 10, draw_y + 10, tank_width - 20, 4)
        pygame.draw.rect(screen, TANK_WHITE, highlight_rect)
        
        turret_center_x = draw_x + tank_width // 2
        turret_center_y = draw_y + tank_height // 2
        pygame.draw.circle(screen, self.color, (turret_center_x, turret_center_y), 8)
        pygame.draw.circle(screen, TANK_BLACK, (turret_center_x, turret_center_y), 8, 2)
        
        barrel_length = 18
        barrel_width = 6
        if self.direction == TANK_UP:
            barrel_rect = pygame.Rect(turret_center_x - barrel_width//2, turret_center_y - barrel_length, 
                                      barrel_width, barrel_length)
        elif self.direction == TANK_RIGHT:
            barrel_rect = pygame.Rect(turret_center_x, turret_center_y - barrel_width//2, 
                                      barrel_length, barrel_width)
        elif self.direction == TANK_DOWN:
            barrel_rect = pygame.Rect(turret_center_x - barrel_width//2, turret_center_y, 
                                      barrel_width, barrel_length)
        else:
            barrel_rect = pygame.Rect(turret_center_x - barrel_length, turret_center_y - barrel_width//2, 
                                      barrel_length, barrel_width)
        
        pygame.draw.rect(screen, TANK_DARK_GRAY, barrel_rect)
        pygame.draw.rect(screen, TANK_BLACK, barrel_rect, 1)

class TankGame:
    """坦克大战游戏类"""
    def __init__(self):
        self.player = None
        self.enemies = []
        self.walls = []
        self.explosions = []
        self.base_pos = (screen_width // 2 - TANK_TILE_SIZE // 2, 
                        screen_height - TANK_TILE_SIZE * 3)
        self.base_destroyed = False
        self.enemy_spawn_timer = 0
        self.max_enemies = 16
        self.total_enemies_to_spawn = LEVEL_11_TANK_ENEMIES
        self.enemies_spawned = 0
        self.level_score = 0
        self.game_won = False
        self.game_over = False
        
        self.generate_map()
        self.spawn_player()
        self.spawn_enemies(3)
    
    def generate_map(self):
        """生成游戏地图"""
        self.walls = []
        cols = screen_width // TANK_TILE_SIZE
        rows = (screen_height - TANK_TILE_SIZE * 4) // TANK_TILE_SIZE
        
        wall_density = 0.08
        steel_density = 0.04
        water_density = 0.02
        
        for row in range(rows):
            for col in range(cols):
                x = col * TANK_TILE_SIZE
                y = row * TANK_TILE_SIZE + TANK_TILE_SIZE * 2
                
                if row == 0 or row == rows - 1 or col == 0 or col == cols - 1:
                    if random.random() < 0.7:
                        self.walls.append({
                            'type': 'brick',
                            'rect': pygame.Rect(x, y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                        })
                    continue
                
                rand = random.random()
                if rand < wall_density:
                    self.walls.append({
                        'type': 'brick',
                        'rect': pygame.Rect(x, y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                    })
                elif rand < wall_density + steel_density:
                    self.walls.append({
                        'type': 'steel',
                        'rect': pygame.Rect(x, y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                    })
                elif rand < wall_density + steel_density + water_density:
                    self.walls.append({
                        'type': 'water',
                        'rect': pygame.Rect(x, y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                    })
        
        # 清除基地周围的障碍物，确保玩家可以移动
        base_x, base_y = self.base_pos
        clear_radius = TANK_TILE_SIZE * 4  # 增加清除半径
        base_cx, base_cy = base_x + TANK_TILE_SIZE // 2, base_y + TANK_TILE_SIZE // 2
        
        self.walls = [
            w for w in self.walls
            if math.sqrt((w['rect'].x + TANK_TILE_SIZE//2 - base_cx)**2 + 
                        (w['rect'].y + TANK_TILE_SIZE//2 - base_cy)**2) >= clear_radius
        ]
        
        # 添加基地保护墙（只使用砖墙，不使用水域）
        protection_walls = [
            pygame.Rect(base_x - TANK_TILE_SIZE, base_y, TANK_TILE_SIZE, TANK_TILE_SIZE),
            pygame.Rect(base_x + TANK_TILE_SIZE, base_y, TANK_TILE_SIZE, TANK_TILE_SIZE),
            pygame.Rect(base_x - TANK_TILE_SIZE, base_y - TANK_TILE_SIZE, TANK_TILE_SIZE, TANK_TILE_SIZE),
            pygame.Rect(base_x, base_y - TANK_TILE_SIZE, TANK_TILE_SIZE, TANK_TILE_SIZE),
            pygame.Rect(base_x + TANK_TILE_SIZE, base_y - TANK_TILE_SIZE, TANK_TILE_SIZE, TANK_TILE_SIZE),
        ]
        
        for rect in protection_walls:
            self.walls.append({
                'type': 'brick',
                'rect': rect
            })

    
    def spawn_player(self):
        """生成玩家坦克 - 确保出生在基地附近且不在障碍物上"""
        # 玩家出生在基地左侧或右侧，距离适中
        base_x, base_y = self.base_pos
        
        # 尝试多个出生位置，选择第一个不与障碍物重叠的位置
        spawn_positions = [
            (base_x - TANK_TILE_SIZE * 2, base_y),  # 基地左侧
            (base_x + TANK_TILE_SIZE * 2, base_y),  # 基地右侧
            (base_x, base_y - TANK_TILE_SIZE * 2),  # 基地上方
            (base_x - TANK_TILE_SIZE * 3, base_y),  # 更远的左侧
            (base_x + TANK_TILE_SIZE * 3, base_y),  # 更远的右侧
        ]
        
        player_x, player_y = spawn_positions[0]  # 默认位置
        
        for pos_x, pos_y in spawn_positions:
            # 检查该位置是否与任何障碍物重叠
            player_rect = pygame.Rect(pos_x, pos_y, TANK_TILE_SIZE, TANK_TILE_SIZE)
            overlap = False
            
            for wall in self.walls:
                if player_rect.colliderect(wall['rect']):
                    overlap = True
                    break
            
            # 检查是否在屏幕范围内
            if (pos_x < 0 or pos_x > screen_width - TANK_TILE_SIZE or 
                pos_y < 0 or pos_y > screen_height - TANK_TILE_SIZE):
                overlap = True
            
            if not overlap:
                player_x, player_y = pos_x, pos_y
                break
        
        # 保存当前的生命值和血量
        if self.player:
            current_lives = self.player.lives
            current_hp = self.player.hp
        else:
            current_lives = 3
            current_hp = 3
        
        self.player = TankClass(player_x, player_y, is_player=True)
        self.player.direction = TANK_UP
        self.player.lives = current_lives
        self.player.hp = current_hp
    
    def spawn_enemies(self, count=3):
        """生成敌方坦克 - 确保不生成在障碍物上"""
        enemy_spawn_points = [
            (TANK_TILE_SIZE * 2, TANK_TILE_SIZE * 3),
            (screen_width // 2 - TANK_TILE_SIZE // 2, TANK_TILE_SIZE * 3),
            (screen_width - TANK_TILE_SIZE * 3, TANK_TILE_SIZE * 3),
            (TANK_TILE_SIZE * 5, TANK_TILE_SIZE * 3),
            (screen_width - TANK_TILE_SIZE * 6, TANK_TILE_SIZE * 3),
            (TANK_TILE_SIZE * 8, TANK_TILE_SIZE * 3),
            (screen_width - TANK_TILE_SIZE * 9, TANK_TILE_SIZE * 3),
        ]
        
        for i in range(count):
            if self.enemies_spawned >= self.total_enemies_to_spawn:
                break
            
            if len(self.enemies) >= self.max_enemies:
                break
            
            # 尝试找到一个合适的出生点
            spawned = False
            for spawn_point in enemy_spawn_points:
                # 检查该位置是否已有坦克
                occupied = False
                for enemy in self.enemies:
                    if enemy.alive:
                        dist = math.sqrt((enemy.x - spawn_point[0])**2 + (enemy.y - spawn_point[1])**2)
                        if dist < TANK_TILE_SIZE * 2:
                            occupied = True
                            break
                
                if occupied:
                    continue
                
                # 检查该位置是否与障碍物重叠
                enemy_rect = pygame.Rect(spawn_point[0], spawn_point[1], TANK_TILE_SIZE, TANK_TILE_SIZE)
                overlap_with_wall = False
                for wall in self.walls:
                    if enemy_rect.colliderect(wall['rect']):
                        overlap_with_wall = True
                        break
                
                if overlap_with_wall:
                    continue
                
                # 找到合适位置，生成敌人
                enemy = TankClass(spawn_point[0], spawn_point[1], is_player=False)
                enemy.direction = TANK_DOWN
                enemy_type = random.choice(['basic', 'fast', 'heavy'])
                if enemy_type == 'fast':
                    enemy.speed = 3
                    enemy.color = TANK_ORANGE
                elif enemy_type == 'heavy':
                    enemy.speed = 1.5
                    enemy.color = TANK_DARK_RED
                
                self.enemies.append(enemy)
                self.enemies_spawned += 1
                spawned = True
                break
            
            # 如果所有预设位置都不合适，随机生成一个位置
            if not spawned:
                for _ in range(20):  # 最多尝试20次
                    rand_x = random.randint(0, (screen_width - TANK_TILE_SIZE) // TANK_TILE_SIZE) * TANK_TILE_SIZE
                    rand_y = random.randint(TANK_TILE_SIZE * 2, TANK_TILE_SIZE * 5)
                    
                    enemy_rect = pygame.Rect(rand_x, rand_y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                    overlap = False
                    
                    for wall in self.walls:
                        if enemy_rect.colliderect(wall['rect']):
                            overlap = True
                            break
                    
                    for enemy in self.enemies:
                        if enemy.alive:
                            dist = math.sqrt((enemy.x - rand_x)**2 + (enemy.y - rand_y)**2)
                            if dist < TANK_TILE_SIZE * 2:
                                overlap = True
                                break
                    
                    if not overlap:
                        enemy = TankClass(rand_x, rand_y, is_player=False)
                        enemy.direction = TANK_DOWN
                        enemy_type = random.choice(['basic', 'fast', 'heavy'])
                        if enemy_type == 'fast':
                            enemy.speed = 3
                            enemy.color = TANK_ORANGE
                        elif enemy_type == 'heavy':
                            enemy.speed = 1.5
                            enemy.color = TANK_DARK_RED
                        
                        self.enemies.append(enemy)
                        self.enemies_spawned += 1
                        break
    
    def respawn_player(self):
        self.spawn_player()
    
    def update(self):
        if self.game_over or self.game_won:
            return
        
        keys = pygame.key.get_pressed()
        
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.player.move(TANK_UP, self.walls, self.enemies)
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.player.move(TANK_DOWN, self.walls, self.enemies)
        elif keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.player.move(TANK_LEFT, self.walls, self.enemies)
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.player.move(TANK_RIGHT, self.walls, self.enemies)
        
        self.player.update()
        
        self.enemy_spawn_timer += 1
        if self.enemy_spawn_timer >= TANK_ENEMY_SPAWN_INTERVAL:
            self.enemy_spawn_timer = 0
            alive_count = len([e for e in self.enemies if e.alive])
            if alive_count < self.max_enemies:
                self.spawn_enemies(1)
        
        for enemy in self.enemies:
            if enemy.alive:
                enemy.update()
                if random.random() < 0.03:
                    if random.random() < 0.4 and self.player.alive:
                        dx = self.player.x - enemy.x
                        dy = self.player.y - enemy.y
                        
                        if abs(dx) > abs(dy):
                            enemy.direction = TANK_RIGHT if dx > 0 else TANK_LEFT
                        else:
                            enemy.direction = TANK_DOWN if dy > 0 else TANK_UP
                    else:
                        enemy.direction = random.choice([TANK_UP, TANK_DOWN, TANK_LEFT, TANK_RIGHT])
                
                old_x, old_y = enemy.x, enemy.y
                enemy.move(enemy.direction, self.walls, [self.player] + self.enemies)
                
                if enemy.x == old_x and enemy.y == old_y:
                    enemy.direction = random.choice([TANK_UP, TANK_DOWN, TANK_LEFT, TANK_RIGHT])
                
                if random.random() < 0.025:
                    enemy.shoot()
        
        self.enemies = [e for e in self.enemies if e.alive]
        
        self.explosions = [e for e in self.explosions if e['progress'] < TANK_EXPLOSION_DURATION]
        for explosion in self.explosions:
            explosion['progress'] += 1
        
        self.check_collisions()
        self.check_game_state()
    
    def check_collisions(self):

        all_tanks = [self.player] + self.enemies
        
        for tank in all_tanks:
            if not tank.alive:
                continue
            
            for bullet in tank.bullets[:]:
                if not bullet.active:
                    continue
                
                bullet_rect = bullet.get_rect()
                
                hit_idx = -1
                for i, wall in enumerate(self.walls):
                    if bullet_rect.colliderect(wall['rect']):
                        bullet.active = False
                        # 砖墙可以被摧毁
                        if wall['type'] == 'brick':
                            hit_idx = i
                            self.add_explosion(wall['rect'].centerx, wall['rect'].centery, 20)
                        # 钢墙和水域不能被摧毁，子弹直接消失
                        elif wall['type'] == 'steel':
                            self.add_explosion(bullet_rect.centerx, bullet_rect.centery, 10)
                        elif wall['type'] == 'water':
                            # 子弹击中水面，产生小水花效果
                            self.add_explosion(bullet_rect.centerx, bullet_rect.centery, 8)
                        break
                
                if hit_idx >= 0:
                    self.walls.pop(hit_idx)
                
                if not bullet.active:
                    continue
                
                for other_tank in all_tanks:
                    if other_tank == tank or not other_tank.alive:
                        continue
                    
                    if bullet.is_player and other_tank.is_player:
                        continue
                    if not bullet.is_player and not other_tank.is_player:
                        continue
                    
                    tank_rect = pygame.Rect(other_tank.x, other_tank.y, TANK_TILE_SIZE, TANK_TILE_SIZE)
                    if bullet_rect.colliderect(tank_rect):
                        bullet.active = False
                        
                        result = other_tank.take_damage()
                        
                        if result == 'dead':
                            other_tank.alive = False
                            self.add_explosion(other_tank.x + TANK_TILE_SIZE//2, 
                                            other_tank.y + TANK_TILE_SIZE//2, 40)
                            
                            if not other_tank.is_player:
                                self.level_score += 100
                        elif result == 'respawn':
                            other_tank.alive = False
                            self.add_explosion(other_tank.x + TANK_TILE_SIZE//2, 
                                            other_tank.y + TANK_TILE_SIZE//2, 40)
                            pygame.time.set_timer(pygame.USEREVENT + 2, 1500)
                        elif result == 'hit':
                            self.add_explosion(other_tank.x + TANK_TILE_SIZE//2, 
                                            other_tank.y + TANK_TILE_SIZE//2, 20)
                        
                        break
                
                base_rect = pygame.Rect(self.base_pos[0], self.base_pos[1], TANK_TILE_SIZE, TANK_TILE_SIZE)
                if bullet_rect.colliderect(base_rect):
                    bullet.active = False
                    self.base_destroyed = True
                    self.add_explosion(self.base_pos[0] + TANK_TILE_SIZE//2, 
                                    self.base_pos[1] + TANK_TILE_SIZE//2, 50)

    
    def add_explosion(self, x, y, size):
        self.explosions.append({
            'x': x,
            'y': y,
            'size': size,
            'progress': 0
        })
    
    def check_game_state(self):
        if (not self.player.alive and self.player.lives <= 0) or self.base_destroyed:
            self.game_over = True
            return
        
        if self.enemies_spawned >= self.total_enemies_to_spawn:
            alive_enemies = [e for e in self.enemies if e.alive]
            if len(alive_enemies) == 0:
                self.game_won = True
    
    def draw(self, screen):
        screen.fill((34, 139, 34))  # 绿色背景（森林绿）
        
        for wall in self.walls:
            if wall['type'] == 'brick':
                self._draw_brick_wall(screen, wall['rect'].x, wall['rect'].y)
            elif wall['type'] == 'steel':
                self._draw_steel_wall(screen, wall['rect'].x, wall['rect'].y)
            elif wall['type'] == 'water':
                self._draw_water(screen, wall['rect'].x, wall['rect'].y)
        
        self._draw_base(screen, self.base_pos[0], self.base_pos[1], self.base_destroyed)
        
        if self.player.alive:
            self.player.draw(screen)
        
        for enemy in self.enemies:
            if enemy.alive:
                enemy.draw(screen)
        
        for explosion in self.explosions:
            self._draw_explosion(screen, explosion['x'], explosion['y'], 
                                explosion['size'], explosion['progress'])
        
        self.draw_ui(screen)
        
        if self.game_over or self.game_won:
            self.draw_end_screen(screen)
    
    def _draw_brick_wall(self, screen, x, y):
        pygame.draw.rect(screen, TANK_BRICK_COLOR, (x, y, TANK_TILE_SIZE, TANK_TILE_SIZE))
        brick_height = TANK_TILE_SIZE // 4
        brick_width = TANK_TILE_SIZE // 2
        
        for row in range(4):
            for col in range(2):
                bx = x + col * brick_width
                by = y + row * brick_height
                
                if row % 2 == 1:
                    bx -= brick_width // 2
                    if col == 0:
                        continue
                
                pygame.draw.rect(screen, TANK_BROWN, (bx + 1, by + 1, brick_width - 2, brick_height - 2))
                pygame.draw.rect(screen, (101, 67, 33), (bx + 1, by + 1, brick_width - 2, brick_height - 2), 1)
    
    def _draw_steel_wall(self, screen, x, y):
        pygame.draw.rect(screen, TANK_STEEL_COLOR, (x, y, TANK_TILE_SIZE, TANK_TILE_SIZE))
        
        for i in range(0, TANK_TILE_SIZE, 8):
            alpha = 150 + (i % 16) * 6
            color = (min(255, alpha), min(255, alpha), min(255, alpha))
            pygame.draw.line(screen, color, (x + i, y), (x + i, y + TANK_TILE_SIZE - 1), 2)
        
        pygame.draw.rect(screen, TANK_DARK_GRAY, (x, y, TANK_TILE_SIZE, TANK_TILE_SIZE), 3)
        
        pygame.draw.circle(screen, TANK_DARK_GRAY, (x + 5, y + 5), 3)
        pygame.draw.circle(screen, TANK_DARK_GRAY, (x + TANK_TILE_SIZE - 5, y + 5), 3)
        pygame.draw.circle(screen, TANK_DARK_GRAY, (x + 5, y + TANK_TILE_SIZE - 5), 3)
        pygame.draw.circle(screen, TANK_DARK_GRAY, (x + TANK_TILE_SIZE - 5, y + TANK_TILE_SIZE - 5), 3)
    
    def _draw_water(self, screen, x, y):
        pygame.draw.rect(screen, TANK_WATER_COLOR, (x, y, TANK_TILE_SIZE, TANK_TILE_SIZE))
        
        wave_offset = int(pygame.time.get_ticks() / 200) % TANK_TILE_SIZE
        for i in range(0, TANK_TILE_SIZE, 8):
            wave_y = y + ((i + wave_offset) % TANK_TILE_SIZE)
            if wave_y < y + TANK_TILE_SIZE:
                pygame.draw.line(screen, TANK_LIGHT_GREEN, (x, wave_y), (x + TANK_TILE_SIZE, wave_y), 2)
    
    def _draw_base(self, screen, x, y, destroyed=False):
        if destroyed:
            pygame.draw.rect(screen, TANK_DARK_GRAY, (x + 5, y + 5, TANK_TILE_SIZE - 10, TANK_TILE_SIZE - 10))
            for _ in range(5):
                rx = x + random.randint(8, TANK_TILE_SIZE - 8)
                ry = y + random.randint(8, TANK_TILE_SIZE - 8)
                pygame.draw.rect(screen, TANK_GRAY, (rx, ry, 6, 6))
        else:
            pygame.draw.rect(screen, TANK_BASE_COLOR, (x + 5, y + 5, TANK_TILE_SIZE - 10, TANK_TILE_SIZE - 10))
            pygame.draw.rect(screen, TANK_ORANGE, (x + 5, y + 5, TANK_TILE_SIZE - 10, TANK_TILE_SIZE - 10), 3)
            
            center_x = x + TANK_TILE_SIZE // 2
            center_y = y + TANK_TILE_SIZE // 2
            
            pygame.draw.circle(screen, TANK_YELLOW, (center_x, center_y), 10)
            pygame.draw.ellipse(screen, TANK_YELLOW, (center_x - 15, center_y - 5, 12, 10))
            pygame.draw.ellipse(screen, TANK_YELLOW, (center_x + 3, center_y - 5, 12, 10))
            pygame.draw.circle(screen, TANK_BLACK, (center_x - 3, center_y - 2), 2)
            pygame.draw.circle(screen, TANK_BLACK, (center_x + 3, center_y - 2), 2)
    
    def _draw_explosion(self, screen, x, y, size, progress):
        if progress < 10:
            radius = int(size * (progress / 10))
            color = TANK_WHITE
        elif progress < 20:
            radius = int(size * (1 - (progress - 10) / 10))
            color = TANK_YELLOW
        else:
            radius = int(size * 0.3 * (1 - (progress - 20) / 10))
            color = TANK_RED
        
        if radius > 0:
            pygame.draw.circle(screen, color, (x, y), radius)
            pygame.draw.circle(screen, TANK_ORANGE, (x, y), max(0, radius - 3))
    
    def draw_ui(self, screen):
        ui_font = get_font('SimHei', 24)
        
        score_text = ui_font.render(f"坦克得分: {self.level_score}", True, TANK_YELLOW)
        screen.blit(score_text, (10, 10))
        
        alive_count = len([e for e in self.enemies if e.alive])
        remaining = self.total_enemies_to_spawn - self.enemies_spawned + alive_count
        enemy_text = ui_font.render(f"敌人: {alive_count} | 剩余: {remaining}", True, TANK_WHITE)
        screen.blit(enemy_text, (10, 40))
        
        if self.player:
            lives_text = ui_font.render(f"生命: {self.player.lives}", True, TANK_GREEN)
            screen.blit(lives_text, (10, 70))
            
            hp_bar_width = 100
            hp_bar_height = 15
            hp_x = 10
            hp_y = 100
            
            pygame.draw.rect(screen, TANK_DARK_GRAY, (hp_x, hp_y, hp_bar_width, hp_bar_height))
            hp_ratio = self.player.hp / self.player.max_hp
            hp_fill_width = int(hp_bar_width * hp_ratio)
            hp_color = TANK_GREEN if hp_ratio > 0.5 else TANK_YELLOW if hp_ratio > 0.25 else TANK_RED
            pygame.draw.rect(screen, hp_color, (hp_x, hp_y, hp_fill_width, hp_bar_height))
            pygame.draw.rect(screen, TANK_WHITE, (hp_x, hp_y, hp_bar_width, hp_bar_height), 2)
            
            hp_text = ui_font.render(f"HP: {self.player.hp}/{self.player.max_hp}", True, TANK_WHITE)
            screen.blit(hp_text, (hp_x + hp_bar_width + 10, hp_y - 2))
        
        hint_font = get_font('SimHei', 18)
        hint_text = hint_font.render("WASD/方向键移动 | 空格射击", True, TANK_GRAY)
        screen.blit(hint_text, (screen_width - 400, 10))
    
    def draw_end_screen(self, screen):
        overlay = pygame.Surface((screen_width, screen_height))
        overlay.set_alpha(180)
        overlay.fill(TANK_BLACK)
        screen.blit(overlay, (0, 0))
        
        big_font = get_font('SimHei', 60)
        small_font = get_font('SimHei', 30)
        
        if self.game_won:
            text = big_font.render("关卡胜利！", True, TANK_YELLOW)
        else:
            text = big_font.render("游戏结束", True, TANK_RED)
        
        text_rect = text.get_rect(center=(screen_width//2, screen_height//2 - 80))
        screen.blit(text, text_rect)
        
        score_text = small_font.render(f"坦克得分: {self.level_score}", True, TANK_WHITE)
        score_rect = score_text.get_rect(center=(screen_width//2, screen_height//2 + 30))
        screen.blit(score_text, score_rect)
        
        restart_text = small_font.render("按 R 重新开始 | 按 C 继续", True, TANK_WHITE)
        restart_rect = restart_text.get_rect(center=(screen_width//2, screen_height//2 + 80))
        screen.blit(restart_text, restart_rect)

class Fruit:
    def __init__(self):
        self.types = [
            {'name': 'apple', 'color': RED, 'points': 1, 'emoji': '🍎'},
            {'name': 'orange', 'color': ORANGE, 'points': 1, 'emoji': '🍊'},
            {'name': 'banana', 'color': YELLOW, 'points': 1, 'emoji': '🍌'},
            {'name': 'grape', 'color': PURPLE, 'points': 1, 'emoji': '🍇'},
            {'name': 'strawberry', 'color': PINK, 'points': 1, 'emoji': '🍓'},
            {'name': 'cherry', 'color': (200, 0, 0), 'points': 1, 'emoji': '🍒'},
        ]
        self.position = (0, 0)
        self.current_type = None
        self.spawn()
    
    def spawn(self, obstacles=[], snake_body=[]):
        """生成新水果"""
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            
            # 确保不生成在障碍物或蛇身上
            if (x, y) not in obstacles and (x, y) not in snake_body:
                self.position = (x, y)
                self.current_type = random.choice(self.types)
                break
    
    def draw(self, surface):
        """绘制水果"""
        x = self.position[0] * CELL_SIZE + CELL_SIZE // 2
        y = self.position[1] * CELL_SIZE + CELL_SIZE // 2
        
        # 绘制水果（圆形，增大尺寸）
        pygame.draw.circle(surface, self.current_type['color'], (x, y), CELL_SIZE // 2 + 5)
        
        # 画个小梗
        pygame.draw.line(surface, DARK_GREEN, (x, y - CELL_SIZE // 2 - 3), (x, y - CELL_SIZE // 2 - 8), 3)
        
        # 画叶子
        leaf_x = x + 5
        leaf_y = y - CELL_SIZE // 2 - 3
        pygame.draw.ellipse(surface, GREEN, (leaf_x, leaf_y - 4, 10, 6))


class IceArrow:
    def __init__(self):
        self.active = False
        self.x = 0
        self.y = -CELL_SIZE
        self.speed = 8
        self.width = CELL_SIZE * 2  # 冰箭宽度加大
        self.height = CELL_SIZE * 3  # 冰箭长度加大
    
    def spawn(self):
        """生成冰箭"""
        self.x = random.randint(0, GRID_WIDTH - 1) * CELL_SIZE
        self.y = -CELL_SIZE * 2
        self.active = True
    
    def update(self):
        """更新冰箭位置"""
        if self.active:
            self.y += self.speed
            if self.y > screen_height:
                self.active = False
    
    def check_collision(self, snake):
        """检查是否击中蛇"""
        if not self.active:
            return False
        
        arrow_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        
        for segment in snake.body:
            seg_rect = pygame.Rect(
                segment[0] * CELL_SIZE,
                segment[1] * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE
            )
            if arrow_rect.colliderect(seg_rect):
                return True
        
        return False
    
    def draw(self, surface):
        """绘制冰箭"""
        if not self.active:
            return
        
        # 冰箭主体（颜色加深）
        arrow_rect = pygame.Rect(self.x + 4, self.y, self.width - 8, self.height)
        pygame.draw.rect(surface, (100, 180, 220), arrow_rect, border_radius=5)  # 深蓝色
        pygame.draw.rect(surface, (150, 200, 240), arrow_rect, 3, border_radius=5)  # 边框
        
        # 冰箭头（更大更明显）
        tip_points = [
            (self.x + self.width // 2, self.y + self.height),
            (self.x + self.width // 2 - 12, self.y + self.height - 20),
            (self.x + self.width // 2 + 12, self.y + self.height - 20)
        ]
        pygame.draw.polygon(surface, (100, 180, 220), tip_points)  # 深蓝箭头
        
        # 闪光效果（增加数量）
        sparkles = [
            (self.x + 8, self.y + 15),
            (self.x + self.width - 8, self.y + 25),
            (self.x + self.width // 2, self.y + 40),
            (self.x + 15, self.y + 35),
            (self.x + self.width - 15, self.y + 45)
        ]
        for sx, sy in sparkles:
            pygame.draw.circle(surface, WHITE, (int(sx), int(sy)), 4)


class Obstacle:
    def __init__(self):
        self.positions = []
    
    def generate(self, count, snake_start_area=[]):
        """生成障碍物"""
        self.positions = []
        
        for _ in range(count):
            while True:
                x = random.randint(2, GRID_WIDTH - 3)
                y = random.randint(2, GRID_HEIGHT - 3)
                
                # 避免生成在蛇的起始区域
                in_start_area = False
                for sx, sy in snake_start_area:
                    if abs(x - sx) < 5 and abs(y - sy) < 5:
                        in_start_area = True
                        break
                
                if (x, y) not in self.positions and not in_start_area:
                    self.positions.append((x, y))
                    break
    
    def draw(self, surface):
        """绘制障碍物（石头形状）"""
        for pos in self.positions:
            x = pos[0] * CELL_SIZE
            y = pos[1] * CELL_SIZE
            
            # 绘制不规则石头形状
            points = [
                (x + 5, y + 2),
                (x + CELL_SIZE - 3, y + 5),
                (x + CELL_SIZE - 2, y + CELL_SIZE - 5),
                (x + CELL_SIZE // 2, y + CELL_SIZE - 2),
                (x + 3, y + CELL_SIZE - 4)
            ]
            pygame.draw.polygon(surface, BROWN, points)
            pygame.draw.polygon(surface, LIGHT_BROWN, points, 2)
            
            # 添加纹理
            pygame.draw.circle(surface, LIGHT_BROWN, (x + 8, y + 8), 3)
            pygame.draw.circle(surface, LIGHT_BROWN, (x + CELL_SIZE - 10, y + 12), 2)


# 生成食物
def generate_food():
    global current_food, food_alpha
    x = random.randint(100, screen_width - 100)
    y = random.randint(100, screen_height - 100)
    current_food = random.choice(FOOD_TYPES)
    food_alpha = 0
    return (x, y)

# 食物绘制函数
def draw_donut(pos, size, color, alpha):
    temp_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    outer_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    pygame.draw.circle(outer_surface, color, (size, size), size)
    outer_surface.set_alpha(alpha)
    temp_surface.blit(outer_surface, (0, 0))
    
    inner_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    bg_color = (255, 248, 240)
    pygame.draw.circle(inner_surface, bg_color, (size, size), size // 2)
    inner_surface.set_alpha(alpha)
    temp_surface.blit(inner_surface, (0, 0))
    
    deco_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    for _ in range(8):
        angle = random.uniform(0, 2 * math.pi)
        x = size + math.cos(angle) * (size - 5)
        y = size + math.sin(angle) * (size - 5)
        deco_color = random.choice([PINK, YELLOW, WHITE])
        pygame.draw.circle(deco_surface, deco_color, (int(x), int(y)), 4)
    deco_surface.set_alpha(alpha)
    temp_surface.blit(deco_surface, (0, 0))
    
    screen.blit(temp_surface, (pos[0]-size, pos[1]-size))

def draw_strawberry(pos, size, color, alpha):
    temp_surface = pygame.Surface((size, size*2), pygame.SRCALPHA)
    body_surface = pygame.Surface((size, size*2), pygame.SRCALPHA)
    pygame.draw.ellipse(body_surface, color, (0, 0, size, size*2))
    body_surface.set_alpha(alpha)
    temp_surface.blit(body_surface, (0, 0))
    
    seed_surface = pygame.Surface((size, size*2), pygame.SRCALPHA)
    for _ in range(15):
        angle = random.uniform(0, math.pi)
        r = random.randint(size//4, size - 5)
        x = size//2 + math.cos(angle) * r
        y = size//2 + math.sin(angle) * r
        pygame.draw.circle(seed_surface, YELLOW, (int(x), int(y)), 2)
    seed_surface.set_alpha(alpha)
    temp_surface.blit(seed_surface, (0, 0))
    
    stem_surface = pygame.Surface((size, size*2), pygame.SRCALPHA)
    pygame.draw.polygon(stem_surface, GREEN, [
        (size//2, 0),
        (size//2-10, -15),
        (size//2, -10),
        (size//2+10, -15)
    ])
    stem_surface.set_alpha(alpha)
    temp_surface.blit(stem_surface, (0, 0))
    
    screen.blit(temp_surface, (pos[0]-size//2, pos[1]-size))

def draw_orange(pos, size, color, alpha):
    temp_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    outer_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    pygame.draw.circle(outer_surface, color, (size, size), size)
    outer_surface.set_alpha(alpha)
    temp_surface.blit(outer_surface, (0, 0))
    
    inner_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    inner_color = (255, 240, 200)
    pygame.draw.circle(inner_surface, inner_color, (size, size), size - 5)
    inner_surface.set_alpha(alpha)
    temp_surface.blit(inner_surface, (0, 0))
    
    line_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        x1 = size + math.cos(rad) * (size - 5)
        y1 = size + math.sin(rad) * (size - 5)
        pygame.draw.line(line_surface, color, (size, size), (x1, y1), 2)
    line_surface.set_alpha(alpha)
    temp_surface.blit(line_surface, (0, 0))
    
    center_surface = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
    pygame.draw.circle(center_surface, color, (size, size), 5)
    center_surface.set_alpha(alpha)
    temp_surface.blit(center_surface, (0, 0))
    
    screen.blit(temp_surface, (pos[0]-size, pos[1]-size))

# 初始化食物
food_pos = generate_food()

# 小动物参数
animal_radius = 40
animal_inner_radius = 30

# 显示鼠标光标
pygame.mouse.set_visible(True)

def draw_text(text, color, pos, font_type=font):
    text_surface = font_type.render(text, True, color)
    screen.blit(text_surface, pos)

def draw_text_alpha(text, color, pos, alpha, font_type=font):
    temp_surface = pygame.Surface((font_type.size(text)[0], font_type.size(text)[1]), pygame.SRCALPHA)
    text_surface = font_type.render(text, True, color)
    temp_surface.set_alpha(alpha)
    temp_surface.blit(text_surface, (0, 0))
    screen.blit(temp_surface, pos)

def check_collision(animal_pos, food_pos):
    ax, ay = animal_pos
    fx, fy = food_pos
    distance = math.hypot(ax - fx, ay - fy)
    food_size = 25 if current_food["name"] != "草莓" else 30
    if current_food["name"] == "橙子切片":
        food_size = 35
    return distance < (animal_radius + food_size) and food_alpha >= 255

# ====================== 排行榜绘制函数 ======================
def draw_leaderboard():
    """在屏幕左下角绘制排行榜"""
    global allNamesDefens
    
    if not allNamesDefens:
        return  # 没有数据时不绘制
    
    # 排行榜显示参数
    start_x_name = 40      # 姓名列X坐标
    start_x_score = 300   # 分数列X坐标
    start_y_title = screen_height - 700  # 标题Y坐标
    start_y_wanJia = screen_height - 750  # 标题Y坐标
    start_y_list = screen_height - 650   # 列表起始Y坐标
    line_height = 30       # 行间距
    max_lines = 20         # 最多显示的行数
    
    # 绘制标题
    draw_text("🏆 排行榜:", BLACK, (20, start_y_title), small_font)
    draw_text(wanJiaName, BLACK, (20, start_y_wanJia), small_font)
    # 绘制学生列表
    for i, item in enumerate(allNamesDefens):
        if i >= max_lines:  # 限制显示数量
            break
        
        if len(item) >= 2:
            name = item[0]     # 学生姓名
            deFen = item[1]    # 学生分数
            
            # 计算当前行的Y坐标
            y_pos = start_y_list + i * line_height
            
            # 边界检查：不超出屏幕底部
            if y_pos < screen_height - 20:
                # 绘制排名（前3名特殊标记）
                rank_text = f"{i + 1}."
                if i == 0:
                    rank_color = (255, 215, 0)  # 金色 - 第1名
                elif i == 1:
                    rank_color = (192, 192, 192)  # 银色 - 第2名
                elif i == 2:
                    rank_color = (205, 127, 50)   # 铜色 - 第3名
                else:
                    rank_color = BLACK
                
                draw_text(rank_text, rank_color, (10, y_pos), small_font)
                
                # 绘制姓名和分数
                draw_text(name, BLACK, (start_x_name, y_pos), small_font)
                draw_text(str(deFen), BLACK, (start_x_score, y_pos), small_font)
# ========================================================================

# 粒子特效类
class ExplosionParticle:
    def __init__(self, x, y, color=None):
        self.x = x
        self.y = y
        self.size = random.randint(5, 15)
        self.color = color if color else random.choice([YELLOW, RED, GREEN, BLUE, PINK])
        self.speed_x = random.randint(-8, 8)
        self.speed_y = random.randint(-8, 8)
        self.life = 30
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.size = max(0, self.size - 0.5)
        self.life -= 1
    
    def draw(self):
        if self.life > 0 and self.size > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.size))

class ConfettiParticle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.size = random.randint(3, 8)
        self.color = random.choice([PINK, YELLOW, RED, GREEN, BLUE, PURPLE, ORANGE])
        self.speed_x = random.uniform(-3, 3)
        self.speed_y = random.uniform(-5, -2)
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-5, 5)
        self.life = random.randint(60, 120)
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.rotation += self.rotation_speed
        self.life -= 1
        self.speed_y += 0.1
    
    def draw(self):
        if self.life > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(self.size))

def create_explosion(x, y, color=None):
    global explosion_particles, explosion_active
    explosion_particles = []
    for _ in range(50):
        explosion_particles.append(ExplosionParticle(x, y, color))
    explosion_active = True

def create_confetti(x, y, count=100):
    global confetti_particles
    confetti_particles = []
    for _ in range(count):
        confetti_particles.append(ConfettiParticle(x, y))

# 迷宫相关函数 - 修复穿墙问题
def check_maze_collision(new_pos):
    """精确的碰撞检测：检测小猫矩形是否与墙壁重叠"""
    x, y = new_pos
    # 创建小猫的碰撞矩形（带半径）
    cat_rect = pygame.Rect(
        x - CAT_RADIUS, 
        y - CAT_RADIUS, 
        CAT_RADIUS * 2, 
        CAT_RADIUS * 2
    )
    # 检测与所有墙壁的碰撞
    for wall in MAZE_WALLS:
        wall_x, wall_y, wall_w, wall_h = wall
        wall_rect = pygame.Rect(wall_x, wall_y, wall_w, wall_h)
        if cat_rect.colliderect(wall_rect):
            return True
    # 检测是否超出屏幕边界
    if (x - CAT_RADIUS < 0 or x + CAT_RADIUS > screen_width or
        y - CAT_RADIUS < 0 or y + CAT_RADIUS > screen_height):
        return True
    return False

def update_maze_cat_pos():
    """更新小猫位置，增加碰撞回退机制"""
    global maze_cat_pos
    # 获取鼠标位置
    target_x, target_y = pygame.mouse.get_pos()
    
    # 计算移动方向
    dx = target_x - maze_cat_pos[0]
    dy = target_y - maze_cat_pos[1]
    distance = math.hypot(dx, dy)
    
    if distance > MOVE_SPEED:
        # 归一化移动向量
        dx = (dx / distance) * MOVE_SPEED
        dy = (dy / distance) * MOVE_SPEED
        
        # 尝试移动
        new_x = maze_cat_pos[0] + dx
        new_y = maze_cat_pos[1] + dy
        
        # 碰撞检测：如果新位置碰撞则不移动
        if not check_maze_collision((new_x, new_y)):
            maze_cat_pos[0] = new_x
            maze_cat_pos[1] = new_y
    else:
        # 鼠标靠近时直接定位（仍检测碰撞）
        if not check_maze_collision((target_x, target_y)):
            maze_cat_pos[0] = target_x
            maze_cat_pos[1] = target_y

def draw_maze():
    for wall in MAZE_WALLS:
        pygame.draw.rect(screen, MAZE_RED, wall)
        pygame.draw.rect(screen, RED, wall, 2)
    
    pygame.draw.circle(screen, GREEN, MAZE_START, 20)
    pygame.draw.circle(screen, WHITE, MAZE_START, 15)
    pygame.draw.circle(screen, FINISH_COLOR, MAZE_FINISH, 25)
    pygame.draw.circle(screen, WHITE, MAZE_FINISH, 20)
    pygame.draw.circle(screen, FINISH_COLOR, MAZE_FINISH, 15)
    
    draw_text("迷宫关卡！到达绿色终点即可通关", BLACK, (screen_width//2 - 300, 30), small_font)
    draw_text("鼠标控制小猫移动，不能穿过红色墙壁！", BLACK, (screen_width//2 - 350, 70), small_font)

def draw_maze_cat(pos):
    global ear_animation_frame, ear_offset, tail_animation_frame, tail_offset_x, tail_offset_y
    
    ear_animation_frame += ear_animation_speed
    ear_offset = math.sin(ear_animation_frame) * 5
    tail_animation_frame += tail_animation_speed
    tail_offset_x = math.sin(tail_animation_frame) * 10
    tail_offset_y = math.cos(tail_animation_frame) * 8
    
    mouse_x, mouse_y = pos
    
    pygame.draw.circle(screen, PINK, (mouse_x, mouse_y), animal_radius)
    pygame.draw.circle(screen, LIGHT_PINK, (mouse_x, mouse_y), animal_inner_radius)
    pygame.draw.circle(screen, BLACK, (mouse_x - 15, mouse_y - 10), 8)
    pygame.draw.circle(screen, WHITE, (mouse_x - 18, mouse_y - 13), 3)
    pygame.draw.circle(screen, BLACK, (mouse_x + 15, mouse_y - 10), 8)
    pygame.draw.circle(screen, WHITE, (mouse_x + 12, mouse_y - 13), 3)
    pygame.draw.polygon(screen, BLACK, [(mouse_x, mouse_y), (mouse_x - 5, mouse_y + 5), (mouse_x + 5, mouse_y + 5)])
    pygame.draw.arc(screen, BLACK, (mouse_x - 10, mouse_y + 5, 20, 15), 0, math.pi, 2)
    pygame.draw.ellipse(screen, YELLOW, (mouse_x - 30, mouse_y + 5, 20, 15))
    pygame.draw.ellipse(screen, YELLOW, (mouse_x + 10, mouse_y + 5, 20, 15))
    ear_height = 50 + ear_offset
    pygame.draw.polygon(screen, PINK, [(mouse_x - 40, mouse_y - 30), (mouse_x - 20, mouse_y - ear_height), (mouse_x - 10, mouse_y - 30)])
    pygame.draw.polygon(screen, PINK, [(mouse_x + 40, mouse_y - 30), (mouse_x + 20, mouse_y - ear_height), (mouse_x + 10, mouse_y - 30)])
    pygame.draw.polygon(screen, LIGHT_PINK, [(mouse_x - 35, mouse_y - 35), (mouse_x - 25, mouse_y - ear_height + 5), (mouse_x - 15, mouse_y - 35)])
    pygame.draw.polygon(screen, LIGHT_PINK, [(mouse_x + 35, mouse_y - 35), (mouse_x + 25, mouse_y - ear_height + 5), (mouse_x + 15, mouse_y - 35)])
    tail_points = [
        (mouse_x + 20, mouse_y + 30),
        (mouse_x + 40 + tail_offset_x, mouse_y + 40 + tail_offset_y),
        (mouse_x + 60 - tail_offset_x, mouse_y + 50 - tail_offset_y),
        (mouse_x + 70 + tail_offset_x, mouse_y + 60 + tail_offset_y)
    ]
    pygame.draw.lines(screen, PINK, False, tail_points, 15)
    pygame.draw.circle(screen, LIGHT_PINK, (mouse_x + 70 + tail_offset_x, mouse_y + 60 + tail_offset_y), 8)

def check_maze_finish(pos):
    distance = math.hypot(pos[0] - MAZE_FINISH[0], pos[1] - MAZE_FINISH[1])
    return distance < (CAT_RADIUS + 25)

# 第三关核心函数
def generate_animal():
    """生成新的小动物和随机的点击要求"""
    global current_animal, animal_pos, required_click, click_prompt_alpha, interaction_complete, feedback_text, feedback_alpha, mouse_hover_animal
    current_animal = random.choice(animal_types)
    # 随机位置（确保在屏幕内）
    animal_pos = (
        random.randint(100, screen_width - 100),
        random.randint(100, screen_height - 100)
    )
    # 随机要求左键/右键
    required_click = random.choice(["左键", "右键"])
    # 重置所有交互状态
    click_prompt_alpha = 0
    interaction_complete = False
    feedback_text = ""
    feedback_alpha = 0
    mouse_hover_animal = False

def check_mouse_hover_animal():
    """检测鼠标是否悬停在小动物上"""
    global mouse_hover_animal
    if not current_animal:
        mouse_hover_animal = False
        return
    
    x, y = animal_pos
    mx, my = mouse_pos
    distance = math.hypot(x - mx, y - my)
    # 判定范围：小动物大小的一半
    mouse_hover_animal = distance < current_animal["size"] // 2

def handle_animal_click(button):
    """处理小动物的点击事件"""
    global score, interaction_complete, feedback_text, feedback_alpha
    # 只有鼠标悬停在小动物上且未完成交互时才处理
    if not mouse_hover_animal or interaction_complete or not current_animal:
        return
    
    # 判断点击类型
    click_type = "左键" if button == 1 else "右键" if button == 3 else ""
    
    # 正确点击
    if click_type == required_click:
        score += 3
        feedback_text = f"正确！+3 分（要求：{required_click}）"
        create_confetti(animal_pos[0], animal_pos[1], 150)
    # 错误点击
    elif click_type != "":
        score = max(0, score - 1)  # 最低 0 分
        feedback_text = f"错误！-1 分（要求：{required_click}，你点了：{click_type}）"
    
    # 更新交互状态
    feedback_alpha = 255
    interaction_complete = True

def draw_animal():
    """绘制小动物（含悬停高亮效果）"""
    global click_prompt_alpha, feedback_alpha
    if not current_animal:
        return
    
    x, y = animal_pos
    size = current_animal["size"]
    color = current_animal["color"]
    
    # 悬停时绘制高亮边框
    if mouse_hover_animal:
        pygame.draw.circle(screen, YELLOW, (x, y), size // 2 + 5, 3)
    
    # 绘制小动物主体
    pygame.draw.circle(screen, color, (x, y), size // 2)
    pygame.draw.circle(screen, WHITE, (x, y), size // 3)
    
    # 绘制眼睛
    eye_size = size // 8
    pygame.draw.circle(screen, BLACK, (x - eye_size, y - eye_size//2), eye_size)
    pygame.draw.circle(screen, BLACK, (x + eye_size, y - eye_size//2), eye_size)
    pygame.draw.circle(screen, WHITE, (x - eye_size + 2, y - eye_size), 2)
    pygame.draw.circle(screen, WHITE, (x + eye_size - 2, y - eye_size), 2)
    
    # 绘制嘴巴
    pygame.draw.arc(screen, BLACK, (x - eye_size, y, eye_size*2, eye_size), 0, math.pi, 2)
    
    # 绘制提示文字（淡入效果）
    if click_prompt_alpha < 255:
        click_prompt_alpha += click_prompt_fade_speed
    prompt_text = f"请点击{required_click}！"
    prompt_x = x - prompt_font.size(prompt_text)[0] // 2
    prompt_y = y + size // 2 + 20
    draw_text_alpha(prompt_text, RED, (prompt_x, prompt_y), click_prompt_alpha, prompt_font)
    
    # 绘制反馈文字
    if feedback_alpha > 0:
        feedback_x = x - prompt_font.size(feedback_text)[0] // 2
        feedback_y = y - size // 2 - 50
        draw_text_alpha(
            feedback_text, 
            GREEN if "正确" in feedback_text else RED,
            (feedback_x, feedback_y), 
            feedback_alpha, 
            prompt_font
        )
        feedback_alpha = max(0, feedback_alpha - 3)

# ====================== 第四关 100% 实现你要的功能 ======================
def init_letter():
    """初始化字母下落"""
    global current_letter, letter_pos, letter_fall, letter_feedback, letter_feedback_alpha
    current_letter = letters[current_letter_index]
    letter_pos = (random.randint(100, screen_width - 100), -50)
    letter_fall = True
    letter_feedback = ""
    letter_feedback_alpha = 0

def update_letter():
    global letter_pos, letter_fall
    if letter_fall:
        # 如果字母还未到达目标位置，继续下落
        if letter_pos[1] < letter_target_y:
            new_y = letter_pos[1] + letter_speed
            # 确保不超过目标位置
            if new_y > letter_target_y:
                new_y = letter_target_y
            letter_pos = (letter_pos[0], new_y)
        # 到达目标位置后停止，letter_fall 保持 True 允许用户继续按键

def draw_virtual_keyboard():
    global flash_timer
    flash_timer += 1
    blink = (flash_timer // 8) % 2 == 0

    # 标准键盘三行布局
    keyboard_rows = [
        ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],      # 第一行 10 个
        ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],           # 第二行 9 个
        ['Z', 'X', 'C', 'V', 'B', 'N', 'M']                      # 第三行 7 个
    ]
    
    key_w = 55
    key_h = 60
    key_spacing = 5  # 按键间距
    
    # 计算每行的起始 X 位置（居中）
    base_y = screen_height - 200  # 键盘整体位置上移
    
    for row_idx, row_keys in enumerate(keyboard_rows):
        # 真实键盘布局：每一行相对于上一行有固定的左偏移
        # 第一行无偏移，第二行左偏约 20 像素，第三行再左偏约 20 像素
        row_offset = row_idx * 20
        row_width = len(row_keys) * (key_w + key_spacing) - key_spacing
        # 先计算无偏移时的居中位置，再应用偏移量（向左偏移）
        start_x = (screen_width // 2 - row_width // 2) - row_offset
        y = base_y + row_idx * (key_h + key_spacing)
        
        for i, c in enumerate(row_keys):
            x = start_x + i * (key_w + key_spacing)
            rect = pygame.Rect(x, y, key_w, key_h)
            
            # 高亮当前字母
            bg_color = YELLOW if (c == current_letter and blink) else WHITE
            pygame.draw.rect(screen, bg_color, rect, border_radius=6)
            pygame.draw.rect(screen, BLACK, rect, 3, border_radius=6)
            
            # 绘制字母
            txt = keyboard_font.render(c, True, BLACK)
            txt_rect = txt.get_rect(center=rect.center)
            screen.blit(txt, txt_rect)

def draw_letter():
    global letter_feedback_alpha  # 添加 global 声明
    surf = letter_font.render(current_letter, True, BLUE)
    r = surf.get_rect(center=letter_pos)
    screen.blit(surf, r)
    draw_virtual_keyboard()

    if letter_feedback_alpha > 0:
        draw_text_alpha(letter_feedback, GREEN if "正确" in letter_feedback else RED,
                       (screen_width//2 - 180, 90), letter_feedback_alpha, prompt_font)
        letter_feedback_alpha = max(0, letter_feedback_alpha - 4)

def handle_letter_key(event):
    global current_letter_index, score, letter_feedback, letter_feedback_alpha, game_stage
    if not letter_fall:
        return
    if event.key >= pygame.K_a and event.key <= pygame.K_z:
        pressed = chr(event.key - pygame.K_a + ord('A')).upper()
        if pressed == current_letter:
            score += 5
            letter_feedback = "✅ 正确！+5 分"
            create_confetti(letter_pos[0], letter_pos[1], 120)
            current_letter_index += 1
            # 检查是否完成所有字母
            if current_letter_index >= 26:
                game_stage = 5  # 进入第五关
                init_number()
            else:
                init_letter()
        else:
            score = max(0, score - 1)
            letter_feedback = f"❌ 请按：{current_letter}"
        letter_feedback_alpha = 255

# ====================== 第五关：数字下落 ======================
def init_number():
    """初始化第五关的数字下落"""
    global current_number, number_pos, number_fall, number_feedback, number_feedback_alpha, happy_face_alpha
    current_number = random.choice(numbers)
    number_pos = (random.randint(100, screen_width - 100), -50)
    number_fall = True
    number_feedback = ""
    number_feedback_alpha = 0
    happy_face_alpha = 0

def update_number():
    """更新数字下落位置"""
    global number_pos, number_fall
    if number_fall:
        # 如果数字还未到达目标位置，继续下落
        if number_pos[1] < number_target_y:
            new_y = number_pos[1] + number_speed
            # 确保不超过目标位置
            if new_y > number_target_y:
                new_y = number_target_y
            number_pos = (number_pos[0], new_y)

def draw_number_keyboard():
    """绘制数字虚拟键盘（0-9）"""
    global flash_timer
    
    # 数字键盘两行布局
    keyboard_rows = [
        ['1', '2', '3', '4', '5', '6', '7', '8', '9'],  # 第一行
        ['0']  # 第二行居中
    ]
    
    key_w = 70
    key_h = 70
    key_spacing = 8
    
    base_y = screen_height - 200
    
    for row_idx, row_keys in enumerate(keyboard_rows):
        row_width = len(row_keys) * (key_w + key_spacing) - key_spacing
        start_x = screen_width // 2 - row_width // 2
        y = base_y + row_idx * (key_h + key_spacing)
        
        for i, c in enumerate(row_keys):
            x = start_x + i * (key_w + key_spacing)
            rect = pygame.Rect(x, y, key_w, key_h)
            
            # 高亮当前数字（闪烁效果）
            bg_color = YELLOW if (c == str(current_number) and flash_timer % 10 < 5) else WHITE
            pygame.draw.rect(screen, bg_color, rect, border_radius=8)
            pygame.draw.rect(screen, BLACK, rect, 4, border_radius=8)
            
            # 绘制数字
            txt = keyboard_font.render(c, True, BLACK)
            txt_rect = txt.get_rect(center=rect.center)
            screen.blit(txt, txt_rect)

def draw_happy_face(x, y, alpha):
    """绘制笑脸表情"""
    face_size = 80
    
    # 创建透明表面
    temp_surface = pygame.Surface((face_size * 2, face_size * 2), pygame.SRCALPHA)
    
    # 脸部（黄色）
    pygame.draw.circle(temp_surface, (255, 255, 0), (face_size, face_size), face_size - 5)
    pygame.draw.circle(temp_surface, BLACK, (face_size, face_size), face_size - 5, 3)
    
    # 眼睛（弯弯的笑眼）
    pygame.draw.arc(temp_surface, BLACK, (face_size - 30, face_size - 25, 20, 15), 0, math.pi, 3)
    pygame.draw.arc(temp_surface, BLACK, (face_size + 10, face_size - 25, 20, 15), 0, math.pi, 3)
    
    # 嘴巴（大大的微笑）
    pygame.draw.arc(temp_surface, BLACK, (face_size - 30, face_size - 10, 60, 40), 0, math.pi, 4)
    
    # 红晕
    pygame.draw.circle(temp_surface, (255, 150, 150), (face_size - 40, face_size + 10), 10)
    pygame.draw.circle(temp_surface, (255, 150, 150), (face_size + 40, face_size + 10), 10)
    
    temp_surface.set_alpha(alpha)
    screen.blit(temp_surface, (x - face_size, y - face_size))

def draw_number():
    """绘制当前数字和反馈"""
    global number_feedback_alpha, happy_face_alpha, flash_timer
    
    # 更新闪烁计时器
    flash_timer += 1
    
    # 绘制数字
    number_surf = big_font.render(str(current_number), True, number_color)
    number_rect = number_surf.get_rect(center=number_pos)
    screen.blit(number_surf, number_rect)
    
    # 绘制数字键盘
    draw_number_keyboard()
    
    # 绘制反馈文字
    if number_feedback_alpha > 0:
        draw_text_alpha(number_feedback, GREEN if "正确" in number_feedback else RED,
                       (screen_width//2 - 180, 90), number_feedback_alpha, prompt_font)
        number_feedback_alpha = max(0, number_feedback_alpha - 4)
    
    # 绘制笑脸（正确时）
    if happy_face_alpha > 0:
        draw_happy_face(number_pos[0], number_pos[1] - 80, happy_face_alpha)
        happy_face_alpha = max(0, happy_face_alpha - 3)

def handle_number_key(event):
    """处理数字按键事件"""
    global current_number, score, number_feedback, number_feedback_alpha, happy_face_alpha, number_correct_count, game_stage
    
    if not number_fall:
        return
    
    # 检查按下的键是否是数字键
    if event.key >= pygame.K_0 and event.key <= pygame.K_9:
        pressed = str(event.key - pygame.K_0)
        if pressed == str(current_number):
            score += 3
            number_correct_count += 1
            number_feedback = f"✅ 正确！+3 分"
            number_feedback_alpha = 255
            happy_face_alpha = 255
            create_confetti(number_pos[0], number_pos[1], 150)
            
            # 检查是否完成目标
            if number_correct_count >= NUMBER_TARGET:
                game_stage = 6  # 进入第六关
                init_sixth_grade()
            else:
                init_number()
        else:
            score = max(0, score - 1)
            number_feedback = f"❌ 错误！-1 分（请按：{current_number}）"
            number_feedback_alpha = 255

# ====================== 第六关：键盘练习 ======================
def init_sixth_grade():
    """初始化第六关"""
    global sixth_grade_letter, sixth_grade_letter_x, sixth_grade_letter_y, sixth_grade_letter_color, sixth_grade_letter_speed
    global sixth_grade_error_timer, sixth_grade_flowers, sixth_grade_flower_timer, sixth_grade_correct_count
    sixth_grade_letter = random.choice([chr(ord('A') + i) for i in range(26)])
    sixth_grade_letter_x = random.randint(100, screen_width - 100)
    sixth_grade_letter_y = -30
    sixth_grade_letter_speed = random.randint(2, 4)
    sixth_grade_letter_color = random.choice([BLUE, PINK, PURPLE, YELLOW, GREEN])
    sixth_grade_error_timer = 0
    sixth_grade_flowers = []
    sixth_grade_flower_timer = 0
    sixth_grade_correct_count = 0

def update_sixth_grade():
    """更新第六关字母位置"""
    global sixth_grade_letter_y, sixth_grade_letter_x
    sixth_grade_letter_y += sixth_grade_letter_speed
    # 如果字母超出屏幕底部，重置
    if sixth_grade_letter_y > screen_height:
        reset_sixth_grade_letter()

def reset_sixth_grade_letter():
    """重置第六关字母"""
    global sixth_grade_letter, sixth_grade_letter_x, sixth_grade_letter_y, sixth_grade_letter_color, sixth_grade_letter_speed
    sixth_grade_letter = random.choice([chr(ord('A') + i) for i in range(26)])
    sixth_grade_letter_x = random.randint(100, screen_width - 100)
    sixth_grade_letter_y = -30
    sixth_grade_letter_speed = random.randint(2, 4)
    sixth_grade_letter_color = random.choice([BLUE, PINK, PURPLE, YELLOW, GREEN])

def draw_sixth_grade_keyboard():
    """绘制第六关的虚拟键盘（带闪烁效果）"""
    global sixth_grade_flash_frame
    
    # 更新闪烁帧
    sixth_grade_flash_frame = (sixth_grade_flash_frame + 1) % 20
    
    keyboard_rows = keyboard_layout
    row_y = screen_height - 130
    row_gap = 40
    col_gap = 35
    
    for row in keyboard_rows:
        row_start_x = (screen_width - (len(row) - 1) * col_gap - 30) // 2
        for col, letter in enumerate(row):
            key_rect = pygame.Rect(row_start_x + col * col_gap, row_y, 30, 30)
            
            # 目标字母闪烁
            if letter == sixth_grade_letter:
                if sixth_grade_flash_frame < 10:
                    pygame.draw.rect(screen, ORANGE, key_rect, border_radius=5)
                else:
                    pygame.draw.rect(screen, WHITE, key_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, key_rect, 3, border_radius=5)
                key_text = keyboard_font.render(letter, True, BLACK)
            else:
                pygame.draw.rect(screen, WHITE, key_rect, border_radius=5)
                pygame.draw.rect(screen, BLACK, key_rect, 1, border_radius=5)
                key_text = keyboard_font.render(letter, True, BLACK)
            
            key_text_rect = key_text.get_rect(center=key_rect.center)
            screen.blit(key_text, key_text_rect)
        row_y += row_gap

def draw_sixth_grade_flowers():
    """绘制第六关撒花效果"""
    global sixth_grade_flowers
    for flower in sixth_grade_flowers:
        flower_x, flower_y, flower_color = flower
        pygame.draw.circle(screen, flower_color, (flower_x, flower_y), 5)
        pygame.draw.circle(screen, flower_color, (flower_x - 6, flower_y - 4), 4)
        pygame.draw.circle(screen, flower_color, (flower_x + 6, flower_y - 4), 4)
        pygame.draw.circle(screen, flower_color, (flower_x - 4, flower_y + 6), 4)
        pygame.draw.circle(screen, flower_color, (flower_x + 4, flower_y + 6), 4)
        flower[1] -= 1
    # 移除超出屏幕的小花
    sixth_grade_flowers = [flower for flower in sixth_grade_flowers if flower[1] > 0]

def handle_sixth_grade_key(event):
    """处理第六关按键事件"""
    global score, sixth_grade_error_timer, sixth_grade_flowers, sixth_grade_flower_timer
    global sixth_grade_correct_count, game_stage
    
    key_pressed = pygame.key.name(event.key).upper()
    
    if key_pressed == sixth_grade_letter:
        # 按对了
        score += 3
        sixth_grade_correct_count += 1
        sixth_grade_flower_timer = 30
        # 生成撒花
        for _ in range(15):
            flower_x = random.randint(sixth_grade_letter_x - 30, sixth_grade_letter_x + 30)
            flower_y = random.randint(sixth_grade_letter_y - 30, sixth_grade_letter_y + 30)
            flower_color = random.choice([PINK, RED, YELLOW, GREEN, PURPLE])
            sixth_grade_flowers.append([flower_x, flower_y, flower_color])
        
        # 检查是否完成目标
        if sixth_grade_correct_count >= SIXTH_GRADE_TARGET:
            game_stage = 7  # 进入最终通关
        else:
            reset_sixth_grade_letter()
    else:
        # 按错了
        if score > 0:
            score -= 1
        sixth_grade_error_timer = 20

def draw_sixth_grade():
    """绘制第六关游戏画面"""
    global sixth_grade_error_timer, sixth_grade_flower_timer
    
    # 绘制下落字母
    letter_surface = big_font.render(sixth_grade_letter, True, sixth_grade_letter_color)
    letter_rect = letter_surface.get_rect(center=(sixth_grade_letter_x, sixth_grade_letter_y))
    screen.blit(letter_surface, letter_rect)
    
    # 绘制键盘
    draw_sixth_grade_keyboard()
    
    # 绘制撒花
    if sixth_grade_flower_timer > 0:
        draw_sixth_grade_flowers()
        sixth_grade_flower_timer -= 1
    
    # 绘制错误提示
    if sixth_grade_error_timer > 0:
        error_text = big_font.render("×", True, RED)
        error_rect = error_text.get_rect(center=(screen_width//2, screen_height//2))
        screen.blit(error_text, error_rect)
        sixth_grade_error_timer -= 1
    
    # 绘制提示文字
    tip_text = prompt_font.render(f"请按下：{sixth_grade_letter}", True, BLUE)
    tip_rect = tip_text.get_rect(center=(screen_width//2, 50))
    screen.blit(tip_text, tip_rect)
    
    # 显示剩余次数
    remaining = SIXTH_GRADE_TARGET - sixth_grade_correct_count
    draw_text(f"还需正确输入：{remaining} 次", BLACK, (screen_width//2 - 150, 100), small_font)

# ====================== 第十关：20 以内加法运算 ======================
def init_tenth_grade():
    """初始化第十关"""
    global tenth_grade_num1, tenth_grade_num2, tenth_grade_user_input, tenth_grade_feedback_text
    global tenth_grade_feedback_time, tenth_grade_correct_count, tenth_grade_feedback_color
    generate_tenth_question()
    tenth_grade_user_input = ""
    tenth_grade_feedback_text = ""
    tenth_grade_feedback_time = 0
    tenth_grade_feedback_color = BLACK
    tenth_grade_correct_count = 0

def generate_tenth_question():
    """生成 20 以内加法题"""
    global tenth_grade_num1, tenth_grade_num2
    tenth_grade_num1 = random.randint(1, 19)
    tenth_grade_num2 = random.randint(1, 20 - tenth_grade_num1)

def draw_tenth_input_box():
    """绘制输入框"""
    global tenth_grade_input_active
    input_rect = pygame.Rect(screen_width//2 + 50, screen_height//2 - 40, 100, 80)
    pygame.draw.rect(screen, WHITE, input_rect, border_radius=10)
    border_color = BLUE if tenth_grade_input_active else GRAY
    pygame.draw.rect(screen, border_color, input_rect, 3, border_radius=10)
    
    if tenth_grade_user_input:
        input_text = big_font.render(tenth_grade_user_input, True, BLACK)
        input_rect_text = input_text.get_rect(center=input_rect.center)
        screen.blit(input_text, input_rect_text)
    
    # 光标闪烁
    if tenth_grade_input_active and pygame.time.get_ticks() % 1000 < 500:
        cursor_x = input_rect.x + 10 + big_font.size(tenth_grade_user_input)[0]
        cursor_y = input_rect.y + 10
        pygame.draw.line(screen, BLACK, (cursor_x, cursor_y), (cursor_x, input_rect.bottom - 10), 3)
    
    return input_rect

def draw_tenth_submit_button():
    """绘制提交按钮"""
    global tenth_grade_button_hover
    button_rect = pygame.Rect(screen_width//2 + 180, screen_height//2 - 40, 100, 80)
    bg_color = PINK if tenth_grade_button_hover else PURPLE
    pygame.draw.rect(screen, bg_color, button_rect, border_radius=10)
    button_text = small_font.render("提交", True, WHITE)
    button_text_rect = button_text.get_rect(center=button_rect.center)
    screen.blit(button_text, button_text_rect)
    return button_rect

def check_tenth_answer():
    """检查答案"""
    global score, tenth_grade_feedback_text, tenth_grade_feedback_time, tenth_grade_user_input
    global tenth_grade_correct_count, game_stage, tenth_grade_feedback_color
    
    # 如果输入为空，不处理
    if not tenth_grade_user_input:
        tenth_grade_feedback_text = "请输入答案！"
        tenth_grade_feedback_color = ORANGE
        tenth_grade_feedback_time = 20
        return
    
    try:
        answer = int(tenth_grade_user_input)
        correct_answer = tenth_grade_num1 + tenth_grade_num2
        
        if answer == correct_answer:
            score += 3
            tenth_grade_correct_count += 1
            tenth_grade_feedback_text = "✓ 回答正确！"
            tenth_grade_feedback_color = GREEN
            create_confetti(screen_width//2, screen_height//2 - 40, 100)
            
            # 检查是否完成目标
            if tenth_grade_correct_count >= TENTH_GRADE_TARGET:
                game_stage = 11  # 进入第十一关：坦克大战
                init_tank_game()  # 初始化坦克游戏
            else:
                generate_tenth_question()
        else:
            if score > 0:
                score -= 1
            tenth_grade_feedback_text = "× 回答错误！"
            tenth_grade_feedback_color = RED
            generate_tenth_question()
        
        tenth_grade_feedback_time = 30  # 反馈显示时间（帧数）
        tenth_grade_user_input = ""
    except ValueError:
        tenth_grade_feedback_text = "请输入数字！"
        tenth_grade_feedback_color = ORANGE
        tenth_grade_feedback_time = 20

def draw_tenth_grade():
    """绘制第十关游戏画面"""
    global tenth_grade_feedback_time
    
    # 绘制加法算式
    font = get_font('SimHei', 60)
    small_font = get_font('SimHei', 30)
    
    question_text = f"{tenth_grade_num1} + {tenth_grade_num2} = ?"
    question_surface = font.render(question_text, True, BLACK)
    screen.blit(question_surface, (screen_width//2 - question_surface.get_width()//2, screen_height//2 - 150))
    
    # 绘制输入框
    input_rect = pygame.Rect(screen_width//2 + 50, screen_height//2 - 40, 100, 80)
    pygame.draw.rect(screen, LIGHT_BLUE if tenth_grade_input_active else GRAY, input_rect, 3)
    pygame.draw.rect(screen, WHITE, input_rect)
    
    # 显示用户输入
    if tenth_grade_user_input:
        input_surface = font.render(tenth_grade_user_input, True, BLACK)
        screen.blit(input_surface, (input_rect.x + 10, input_rect.y + 10))
    
    # 绘制提交按钮
    button_rect = pygame.Rect(screen_width//2 + 180, screen_height//2 - 40, 100, 80)
    button_color = GREEN if tenth_grade_button_hover else DARK_GREEN
    pygame.draw.rect(screen, button_color, button_rect)
    pygame.draw.rect(screen, BLACK, button_rect, 3)
    
    submit_text = small_font.render("提交", True, WHITE)
    screen.blit(submit_text, (button_rect.x + 25, button_rect.y + 25))
    
    # 显示反馈
    if tenth_grade_feedback_time > 0:
        feedback_font = get_font('SimHei', 40)
        feedback_surface = feedback_font.render(tenth_grade_feedback_text, True, tenth_grade_feedback_color)
        screen.blit(feedback_surface, (screen_width//2 - feedback_surface.get_width()//2, screen_height//2 + 80))
        tenth_grade_feedback_time -= 1
    
    # 显示进度
    progress_text = small_font.render(f"正确次数：{tenth_grade_correct_count}/{TENTH_GRADE_TARGET}", True, BLACK)
    screen.blit(progress_text, (screen_width//2 - 150, screen_height//2 + 150))
    
    remaining = TENTH_GRADE_TARGET - tenth_grade_correct_count
    draw_text(f"还需正确输入：{remaining} 次", BLACK, (screen_width//2 - 150, screen_height//2 + 200), small_font)

# ====================== 第十一关：坦克大战 ======================
def init_tank_game():
    """初始化第十一关：坦克大战"""
    global tank_game_instance, tank_level_score, tank_enemies_destroyed
    tank_game_instance = TankGame()
    tank_level_score = 0
    tank_enemies_destroyed = 0

def handle_tank_game_key(event):
    """处理坦克关卡的键盘事件"""
    global tank_game_instance
    
    if tank_game_instance and event.type == pygame.KEYDOWN:
        if event.key == pygame.K_SPACE:
            tank_game_instance.player.shoot()
        elif event.key == pygame.K_r:
            # 重新开始坦克关卡
            init_tank_game()
        elif event.key == pygame.K_c:
            # 继续到下一关（如果胜利）
            if tank_game_instance.game_won:
                next_level_after_tank()

def next_level_after_tank():
    """坦克关卡完成后进入下一关"""
    global game_stage, score, tank_level_score
    
    # 将坦克关卡得分加到总分（可选，根据需求决定是否添加）
    # score += tank_level_score // 10  # 例如：坦克得分的1/10加入总分
    
    game_stage = 12  # 进入第十二关：最终通关
def restart_full_game():
    """完全重新开始游戏"""
    global game_stage, score, mouse_eat_count, animal_click_count
    global letter_correct_count, number_correct_count, sixth_grade_correct_count
    global eighth_grade_correct_count, tenth_grade_correct_count
    global snake_game, memory_game, maze_complete, tank_game_instance
    global tank_level_score, tank_enemies_destroyed
    
    game_stage = 1
    score = 0
    mouse_eat_count = 0
    animal_click_count = 0
    letter_correct_count = 0
    number_correct_count = 0
    sixth_grade_correct_count = 0
    eighth_grade_correct_count = 0
    tenth_grade_correct_count = 0
    maze_complete = False
    confetti_particles.clear()
    
    # 重置第一关状态
    food_pos = generate_food()
    snake_game = None
    memory_game = None
    tank_game_instance = None
    tank_level_score = 0
    tank_enemies_destroyed = 0

def draw_tank_game():
    """绘制坦克关卡"""
    global tank_game_instance
    
    if tank_game_instance:
        tank_game_instance.draw(screen)

def update_tank_game():
    """更新坦克关卡逻辑"""
    global tank_game_instance, tank_enemies_destroyed
    
    if tank_game_instance:
        old_destroyed = tank_enemies_destroyed
        tank_game_instance.update()
        
        # 跟踪已消灭的敌人数量
        current_destroyed = tank_game_instance.total_enemies_to_spawn - (
            tank_game_instance.enemies_spawned - len([e for e in tank_game_instance.enemies if not e.alive])
        )
        tank_enemies_destroyed = max(tank_enemies_destroyed, current_destroyed)


def handle_tenth_grade_mouse_click(pos):
    """处理第十关鼠标点击事件"""
    global tenth_grade_input_active, tenth_grade_button_hover
    
    input_rect = pygame.Rect(screen_width//2 + 50, screen_height//2 - 40, 100, 80)
    if input_rect.collidepoint(pos):
        tenth_grade_input_active = True
    else:
        tenth_grade_input_active = False
    
    button_rect = pygame.Rect(screen_width//2 + 180, screen_height//2 - 40, 100, 80)
    if button_rect.collidepoint(pos) and tenth_grade_user_input:
        check_tenth_answer()
    elif button_rect.collidepoint(pos) and not tenth_grade_user_input:
        # 如果输入为空点击提交，给出提示
        global tenth_grade_feedback_text, tenth_grade_feedback_time, tenth_grade_feedback_color
        tenth_grade_feedback_text = "请输入答案！"
        tenth_grade_feedback_color = ORANGE
        tenth_grade_feedback_time = 20

def handle_tenth_grade_mouse_motion(pos):
    """处理第十关鼠标移动事件"""
    global tenth_grade_button_hover
    button_rect = pygame.Rect(screen_width//2 + 180, screen_height//2 - 40, 100, 80)
    tenth_grade_button_hover = button_rect.collidepoint(pos)

def handle_tenth_grade_key(event):
    """处理第十关键盘事件"""
    global tenth_grade_user_input
    
    if not tenth_grade_input_active:
        return
    
    if event.key == pygame.K_RETURN:
        if tenth_grade_user_input:
            check_tenth_answer()
    elif event.key == pygame.K_BACKSPACE:
        tenth_grade_user_input = tenth_grade_user_input[:-1]
    elif event.unicode.isdigit():
        if len(tenth_grade_user_input) < 2:
            tenth_grade_user_input += event.unicode


# ====================== 第八关：弓箭手射击训练 ======================
def init_eighth_grade():
    """初始化第八关"""
    global archer_pos, arrow_pos, arrow_flying, wolf_pos, wolf_direction
    global eighth_grade_correct_count, eighth_grade_feedback, eighth_grade_feedback_alpha
    archer_pos = [100, screen_height // 2]
    arrow_pos = [0, 0]
    arrow_flying = False
    wolf_pos = [screen_width - 150, screen_height // 2]
    wolf_direction = 1
    eighth_grade_correct_count = 0
    eighth_grade_feedback = ""
    eighth_grade_feedback_alpha = 0

def draw_archer(pos):
    """绘制弓箭手"""
    x, y = pos
    
    # 身体（使用渐变色效果）
    body_gradient = pygame.Surface((60, 60), pygame.SRCALPHA)
    for i in range(60):
        alpha = 255 - i * 2
        pygame.draw.circle(body_gradient, (255, 182, 193, alpha), (30, 30), 30)
    screen.blit(body_gradient, (x - 30, y - 30))
    
    # 头部
    pygame.draw.circle(screen, (255, 200, 210), (x, y - 40), 20)
    pygame.draw.circle(screen, WHITE, (x, y - 40), 15)
    
    # 眼睛（更生动）
    pygame.draw.circle(screen, BLACK, (x + 5, y - 45), 4)
    pygame.draw.circle(screen, WHITE, (x + 7, y - 47), 1)  # 高光
    
    # 眉毛
    pygame.draw.arc(screen, BLACK, (x - 10, y - 50, 30, 15), 0, math.pi, 2)
    
    # 嘴巴
    pygame.draw.arc(screen, BLACK, (x - 5, y - 30, 10, 8), 0, math.pi, 1)
    
    # 手臂（更自然的姿势）
    pygame.draw.line(screen, (255, 182, 193), (x + 15, y - 20), (x + 45, y - 15), 6)
    pygame.draw.line(screen, (255, 182, 193), (x + 15, y + 20), (x + 45, y + 15), 6)
    
    # 手部
    pygame.draw.circle(screen, (255, 200, 210), (x + 45, y - 15), 5)
    pygame.draw.circle(screen, (255, 200, 210), (x + 45, y + 15), 5)
    
    # 腿部（更详细）
    pygame.draw.line(screen, BROWN, (x, y + 30), (x - 20, y + 65), 7)
    pygame.draw.line(screen, BROWN, (x, y + 30), (x + 20, y + 65), 7)
    
    # 鞋子
    pygame.draw.ellipse(screen, BROWN, (x - 25, y + 60, 15, 10))
    pygame.draw.ellipse(screen, BROWN, (x + 10, y + 60, 15, 10))
    
    # 弓（更漂亮的弓）
    # 弓身
    pygame.draw.arc(screen, (139, 69, 19), (x + 40, y - 35, 25, 70), -math.pi/2, math.pi/2, 5)
    # 弓的装饰
    pygame.draw.circle(screen, (218, 165, 32), (x + 40, y - 35), 5)
    pygame.draw.circle(screen, (218, 165, 32), (x + 40, y + 35), 5)
    # 弓弦
    if not arrow_flying:
        pygame.draw.line(screen, (100, 100, 100), (x + 40, y - 30), (x + 40, y + 30), 2)
        # 弓弦装饰
        pygame.draw.circle(screen, (255, 215, 0), (x + 40, y), 3)

def draw_arrow(pos):
    """绘制弓箭"""
    x, y = pos
    # 箭杆（更详细）
    pygame.draw.line(screen, (139, 69, 19), (x, y), (x + 35, y), 5)
    # 箭头（更锋利）
    pygame.draw.polygon(screen, (128, 128, 128), [(x + 35, y), (x + 25, y - 6), (x + 25, y + 6)])
    # 箭头装饰
    pygame.draw.polygon(screen, (255, 215, 0), [(x + 32, y), (x + 28, y - 3), (x + 28, y + 3)])
    # 箭羽（更漂亮）
    pygame.draw.polygon(screen, WHITE, [(x, y), (x - 12, y - 8), (x - 8, y), (x - 12, y + 8)])
    # 箭羽装饰
    pygame.draw.line(screen, (100, 100, 100), (x - 4, y - 4), (x - 10, y), 1)
    pygame.draw.line(screen, (100, 100, 100), (x - 4, y + 4), (x - 10, y), 1)

def draw_wolf(pos, size):
    """绘制大灰狼"""
    x, y = pos
    
    # 身体
    pygame.draw.ellipse(screen, GRAY, (x - size//2, y - size//2, size, size))
    pygame.draw.ellipse(screen, (150, 150, 150), (x - size//2 + 5, y - size//2 + 5, size - 10, size - 10))
    
    # 头部
    pygame.draw.circle(screen, GRAY, (x, y - size//2 - 10), size//3)
    
    # 耳朵
    pygame.draw.polygon(screen, GRAY, [(x - 15, y - size//2 - 30), (x - 20, y - size//2 - 50), (x - 5, y - size//2 - 35)])
    pygame.draw.polygon(screen, GRAY, [(x + 15, y - size//2 - 30), (x + 20, y - size//2 - 50), (x + 5, y - size//2 - 35)])
    
    # 眼睛
    pygame.draw.circle(screen, RED, (x - 10, y - size//2 - 15), 6)
    pygame.draw.circle(screen, RED, (x + 10, y - size//2 - 15), 6)
    pygame.draw.circle(screen, BLACK, (x - 10, y - size//2 - 15), 3)
    pygame.draw.circle(screen, BLACK, (x + 10, y - size//2 - 15), 3)
    
    # 嘴巴
    pygame.draw.ellipse(screen, BLACK, (x - 10, y - size//2, 20, 10))

def update_wolf():
    """更新大灰狼位置（上下移动）"""
    global wolf_pos, wolf_direction
    wolf_pos[1] += wolf_speed * wolf_direction
    
    # 边界检测
    if wolf_pos[1] < 150 or wolf_pos[1] > screen_height - 150:
        wolf_direction *= -1

def update_arrow():
    """更新弓箭位置"""
    global arrow_pos, arrow_flying
    if arrow_flying:
        arrow_pos[0] += arrow_speed
        # 超出屏幕右侧
        if arrow_pos[0] > screen_width:
            arrow_flying = False
            arrow_pos = [0, 0]

def check_arrow_hit():
    """检查弓箭是否命中大灰狼"""
    global arrow_pos, arrow_flying, wolf_pos, eighth_grade_correct_count, eighth_grade_feedback, eighth_grade_feedback_alpha, game_stage, score
    
    if not arrow_flying:
        return
    
    # 检查弓箭是否超出屏幕
    if arrow_pos[0] > screen_width:
        arrow_flying = False
        arrow_pos = [0, 0]
        return
    
    # 计算弓箭和大灰狼身体的距离
    dx = arrow_pos[0] - wolf_pos[0]
    dy = arrow_pos[1] - wolf_pos[1]
    distance_body = math.hypot(dx, dy)
    
    # 计算弓箭和大灰狼头部的距离
    wolf_head_x = wolf_pos[0]
    wolf_head_y = wolf_pos[1] - wolf_size // 2 - 10
    dx_head = arrow_pos[0] - wolf_head_x
    dy_head = arrow_pos[1] - wolf_head_y
    distance_head = math.hypot(dx_head, dy_head)
    
    # 命中判定（身体或头部）
    if distance_body < wolf_size // 2 or distance_head < wolf_size // 3:
        eighth_grade_correct_count += 1
        score += 3
        eighth_grade_feedback = "射中了！+3 分"
        eighth_grade_feedback_alpha = 255
        create_confetti(wolf_pos[0], wolf_pos[1], 150)
        
        # 检查是否完成目标
        if eighth_grade_correct_count >= EIGHTH_GRADE_TARGET:
            game_stage = 9  # 进入最终通关
        
        # 重置弓箭
        arrow_flying = False
        arrow_pos = [0, 0]

def draw_eighth_grade():
    """绘制第八关游戏画面"""
    global eighth_grade_feedback_alpha
    
    # 绘制射击台
    platform_x = screen_width//2 - shooting_platform_width//2
    platform_y = shooting_platform_y + 70
    pygame.draw.rect(screen, PURPLE, (platform_x, platform_y, shooting_platform_width, shooting_platform_height))
    draw_text("射击台", WHITE, (screen_width//2 - 40, platform_y + 5), small_font)
    
    # 绘制弓箭手
    draw_archer(archer_pos)
    
    # 绘制弓箭
    if arrow_flying or (not arrow_flying and archer_dragging):
        arrow_draw_pos = arrow_pos if arrow_flying else (archer_pos[0] + 40, archer_pos[1])
        draw_arrow(arrow_draw_pos)
    
    # 绘制大灰狼
    draw_wolf(wolf_pos, wolf_size)
    
    # 绘制反馈文字
    if eighth_grade_feedback_alpha > 0:
        draw_text_alpha(eighth_grade_feedback, GREEN, (screen_width//2 - 100, 100), eighth_grade_feedback_alpha, prompt_font)
        eighth_grade_feedback_alpha -= 5
    
    # 显示提示
    draw_text("左键拖动弓箭手到射击台，右键发射！", BLACK, (screen_width//2 - 250, 20), prompt_font)
    
    # 检查弓箭手是否在发射台上
    platform_x = screen_width//2 - shooting_platform_width//2
    platform_y = shooting_platform_y + 70
    on_platform = archer_pos[0] >= platform_x and archer_pos[0] <= platform_x + shooting_platform_width and archer_pos[1] >= platform_y and archer_pos[1] <= platform_y + shooting_platform_height
    
    # 显示发射状态提示
    if on_platform:
        draw_text("✅ 可以发射！", GREEN, (screen_width//2 - 100, 60), prompt_font)
    else:
        draw_text("❌ 请先将弓箭手拖到发射台上！", RED, (screen_width//2 - 200, 60), prompt_font)
    
    # 显示剩余次数
    remaining = EIGHTH_GRADE_TARGET - eighth_grade_correct_count
    draw_text(f"还需射中：{remaining} 次", BLACK, (20, 70), small_font)

def handle_eighth_grade_mouse_click(pos, button):
    """处理第八关鼠标点击事件"""
    global archer_dragging, arrow_flying, arrow_pos
    
    if button == 1:  # 左键
        # 检查是否点击了弓箭手
        dx = pos[0] - archer_pos[0]
        dy = pos[1] - archer_pos[1]
        if math.hypot(dx, dy) < 50:
            archer_dragging = True
    
    elif button == 3:  # 右键
        # 发射弓箭（只有在射击台上才能发射）
        platform_x = screen_width//2 - shooting_platform_width//2
        platform_y = shooting_platform_y + 70
        # 检查弓箭手是否在射击台上
        if not arrow_flying and archer_pos[0] >= platform_x and archer_pos[0] <= platform_x + shooting_platform_width and archer_pos[1] >= platform_y and archer_pos[1] <= platform_y + shooting_platform_height:
            arrow_flying = True
            arrow_pos = [archer_pos[0] + 40, archer_pos[1]]

def handle_eighth_grade_mouse_motion(pos):
    """处理第八关鼠标移动事件"""
    global archer_pos
    if archer_dragging:
        # 允许弓箭手移动到屏幕中间的发射台位置
        archer_pos[0] = min(max(100, pos[0]), screen_width - 100)
        archer_pos[1] = max(100, min(pos[1], screen_height - 100))

def handle_eighth_grade_mouse_up():
    """处理第八关鼠标松开事件"""
    global archer_dragging
    archer_dragging = False

# ====================== Windows键拦截功能 ======================
def setup_windows_key_hook():
    """设置低级别键盘钩子来拦截 Windows 键"""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        
        # 定义 LRESULT 类型（兼容不同 Python 版本）
        try:
            LRESULT = wintypes.LRESULT
        except AttributeError:
            LRESULT = ctypes.c_long
        
        try:
            HHOOK = wintypes.HHOOK
        except AttributeError:
            HHOOK = ctypes.c_void_p
        
        try:
            WPARAM = wintypes.WPARAM
        except AttributeError:
            WPARAM = ctypes.c_ulong
        
        try:
            LPARAM = wintypes.LPARAM
        except AttributeError:
            LPARAM = ctypes.c_long
        
        # 设置 CallNextHookEx 的正确参数类型（修复64位系统指针类型问题）
        user32.CallNextHookEx.argtypes = [HHOOK, ctypes.c_int, WPARAM, LPARAM]
        user32.CallNextHookEx.restype = LRESULT
        
        # 定义 KBDLLHOOKSTRUCT 结构（用于获取键盘事件信息）
        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [
                ("vkCode", wintypes.DWORD),
                ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", LPARAM)
            ]
        
        # 定义钩子回调函数类型
        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, WPARAM, LPARAM)
        
        # 钩子回调函数
        def hook_callback(nCode, wParam, lParam):
            if nCode >= 0:
                # 获取键盘钩子结构
                kb_struct = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vkCode = kb_struct.vkCode
                # 拦截 Windows 键（左右都拦截）
                if vkCode == VK_LWIN or vkCode == VK_RWIN:
                    return 1  # 返回非零表示已处理，不传递给系统
                # 拦截Shift键按下事件，防止触发粘滞键
                # 拦截左右Shift键
                if vkCode == 0x10 or vkCode == 0xA0 or vkCode == 0xA1:  # VK_SHIFT, VK_LSHIFT, VK_RSHIFT
                    # 检查是否是按下事件
                    if wParam == 0x0100:  # WM_KEYDOWN
                        # 完全拦截Shift键事件，防止触发粘滞键
                        # 注意：这会阻止系统接收到Shift键事件，包括粘滞键提示
                        # 但游戏仍然可以通过pygame.key.get_pressed()检测Shift键
                        return 1
            return user32.CallNextHookEx(None, nCode, wParam, lParam)
        
        # 保存回调函数引用，防止被垃圾回收
        hook_callback_ref = HOOKPROC(hook_callback)
        
        # 安装钩子 (13 = WH_KEYBOARD_LL 低级别键盘钩子)
        hHook = user32.SetWindowsHookExW(13, hook_callback_ref, kernel32.GetModuleHandleW(None), 0)
        
        if hHook:
            print("✅ Windows 键拦截已启用")
            return hHook, hook_callback_ref
        else:
            print("❌ Windows 键拦截启用失败")
            return None, None
    except Exception as e:
        print(f"⚠️ Windows 键拦截初始化失败: {e}")
        return None, None

def uninstall_windows_key_hook(hook, callback_ref):
    """卸载 Windows 键钩子"""
    if hook:
        try:
            ctypes.windll.user32.UnhookWindowsHookEx(hook)
            print("✅ Windows 键拦截已禁用")
        except Exception as e:
            print(f"⚠️ 卸载钩子失败: {e}")

# # ====================== 服务器通信功能 ======================
# def receive_full_data(client):
#     """接收完整数据"""
#     data = b''
#     try:
#         # 设置接收超时，避免无限等待
#         client.settimeout(0.5)  # 减少超时时间，避免长时间阻塞
#         while True:
#             chunk = client.recv(4096)
#             if not chunk:
#                 break
#             data += chunk
#     except socket.timeout:
#         # 超时后返回已接收的数据
#         pass
#     except Exception as e:
#         print(f"⚠️ 接收数据失败: {e}")
#     return data.decode('utf-8')

def communicate_with_server():
    """与服务器的通信线程"""
    global allNamesDefens, wanJiaName, score, client_socket, should_shutdown
    reconnect_attempts = 0
    max_reconnect_attempts = 10  # 最大重连次数
    try:
        # 首次连接时接收初始数据
        data1 = client_socket.recv(4096).decode('utf-8')
        if data1:
            print(f"📥 收到初始数据: {data1[:100]}...")  # 打印前100个字符
            try:
                student_list = json.loads(data1)
                print(f"✅ 解析成功，数据类型: {type(student_list)}, 长度: {len(student_list) if isinstance(student_list, list) else 'N/A'}")
                allNamesDefens = []
                
                # 提取每个学生的姓名和分数
                for student in student_list:
                    if 'name' in student and 'deFen' in student:
                        allNamesDefens.append([student['name'], student['deFen']])
                
                # 按分数降序排序
                allNamesDefens.sort(key=lambda x: int(x[1]), reverse=True)
                print(f"✅ 加载了 {len(allNamesDefens)} 个学生数据")
            except json.JSONDecodeError:
                print("⚠️ 初始数据解析失败")
                print(f"   原始数据: {data1}")
        else:
            print("⚠️ 未收到初始数据")
        # 通信循环
        while True:
            # 检查是否应该关闭
            if should_shutdown:
                print("🔴 收到关闭指令，退出通信线程")
                break
            
            try:
                # 发送当前玩家的分数
                player_info = {
                    "name": wanJiaName,
                    "deFen": score
                }
                client_socket.send(json.dumps(player_info).encode('utf-8'))
                
                # 等待一小段时间，确保服务器有时间处理
                #time.sleep(0.2)
                
                # 接收服务器返回的排行榜数据
                #data = receive_full_data(client_socket)
                data = client_socket.recv(4096).decode('utf-8')
    
                message = json.loads(data)
                
                # 检查是否是关闭指令
                if isinstance(message, dict) and message.get('type') == 'shutdown_command':
                    print("🔴 收到服务器关闭指令")
                    should_shutdown = True
                    break
                
                # 否则处理为排行榜数据
                allNamesDefens = []
                
                # 提取每个学生的姓名和分数
                for student in message:
                    if 'name' in student and 'deFen' in student:
                        allNamesDefens.append([student['name'], student['deFen']])
                
                # 按分数降序排序
                allNamesDefens.sort(key=lambda x: int(x[1]), reverse=True)
            
                        
        
                # 每0.2秒发送一次数据
                time.sleep(0.2)

            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError) as e:
                print(f"⚠️ 服务器断开连接: {e}")
                 # 如果已经收到关闭指令，不再重连
                if should_shutdown:
                    print("🔴 已收到关闭指令，停止重连")
                    break
                # 尝试重新连接
                reconnect_attempts += 1
                if reconnect_attempts > max_reconnect_attempts:
                    print(f"❌ 重连次数超过限制 ({max_reconnect_attempts})，停止重连")
                    break
                    
                try:
                    if client_socket:
                        client_socket.close()
                    # 重新连接服务器
                    print(f"🔄 尝试重新连接 ({reconnect_attempts}/{max_reconnect_attempts})...")
                    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    client_socket.connect((server_ip, server_port))
                    print(f"✅ 重新连接到服务器 {server_ip}:{server_port}")
                    # 重新接收初始数据
                    data1 = client_socket.recv(4096).decode('utf-8')
                    if data1:
                        try:
                            student_list = json.loads(data1)
                            allNamesDefens = []
                            for student in student_list:
                                if 'name' in student and 'deFen' in student:
                                    allNamesDefens.append([student['name'], student['deFen']])
                            allNamesDefens.sort(key=lambda x: int(x[1]), reverse=True)
                        except json.JSONDecodeError:
                            pass
                    # 重连成功，重置计数
                    reconnect_attempts = 0
                except Exception as re_conn_error:
                    print(f"❌ 重新连接失败: {re_conn_error}")
                    # 等待一段时间后再次尝试
                    time.sleep(5)
                
            except Exception as e:
                print(f"⚠️ 通信错误: {e}")
                # 如果已经收到关闭指令，不再重连
                if should_shutdown:
                    print("🔴 已收到关闭指令，停止重连")
                    break
                # 尝试重新连接
                reconnect_attempts += 1
                if reconnect_attempts > max_reconnect_attempts:
                    print(f"❌ 重连次数超过限制 ({max_reconnect_attempts})，停止重连")
                    break
                    
                try:
                    if client_socket:
                        client_socket.close()
                    # 重新连接服务器
                    print(f"🔄 尝试重新连接 ({reconnect_attempts}/{max_reconnect_attempts})...")
                    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    client_socket.connect((server_ip, server_port))
                    print(f"✅ 重新连接到服务器 {server_ip}:{server_port}")
                    # 重新接收初始数据
                    data1 = client_socket.recv(4096).decode('utf-8')
                    if data1:
                        try:
                            student_list = json.loads(data1)
                            allNamesDefens = []
                            for student in student_list:
                                if 'name' in student and 'deFen' in student:
                                    allNamesDefens.append([student['name'], student['deFen']])
                            allNamesDefens.sort(key=lambda x: int(x[1]), reverse=True)
                        except json.JSONDecodeError:
                            pass
                except Exception as re_conn_error:
                    print(f"❌ 重新连接失败: {re_conn_error}")
                    # 等待一段时间后再次尝试
                    time.sleep(5)
    except Exception as e:
        print(f"⚠️ 服务器通信线程异常: {e}")

def start_server_communication():
    """启动服务器通信线程"""
    global client_socket
    try:
        # 创建TCP socket连接
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((server_ip, server_port))
        print(f"✅ 成功连接到服务器 {server_ip}:{server_port}")
        
        # 启动后台通信线程
        thread = threading.Thread(target=communicate_with_server, daemon=True)
        thread.start()
        print("✅ 服务器通信线程已启动")
    except Exception as e:
        print(f"❌ 连接服务器失败: {e}")
        client_socket = None
# ========================================================================
# ========================================================================

# 初始化
generate_animal()

# F1+F7组合键退出机制
f1_pressed = False  # 记录F1是否已按下
f1_press_time = 0   # F1按下的时间戳
COMBO_TIMEOUT = 3000  # F1和F7之间最大间隔时间（毫秒）

# Shift键连续按下检测
shift_press_count = 0  # 记录Shift键按下次数
shift_last_press_time = 0  # 上次Shift键按下的时间戳
SHIFT_TIMEOUT = 1000  # Shift键连续按下的最大间隔时间（毫秒）
shift_key_state = False  # 记录Shift键当前状态

# 禁用粘滞键（使用多种方法确保禁用）
import winreg
import ctypes

try:
    # 方法1：修改注册表
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Control Panel\\Accessibility\\StickyKeys", 0, winreg.KEY_SET_VALUE)
    winreg.SetValueEx(key, "Flags", 0, winreg.REG_SZ, "506")
    winreg.CloseKey(key)
    
    # 方法2：使用Windows API发送禁用粘滞键的消息
    # 定义常量
    SPI_SETSTICKYKEYS = 0x003B
    
    # 定义STICKYKEYS结构
    class STICKYKEYS(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint),
            ("dwFlags", ctypes.c_uint)
        ]
    
    sk = STICKYKEYS()
    sk.cbSize = ctypes.sizeof(STICKYKEYS)
    sk.dwFlags = 0x00000000  # 禁用所有粘滞键功能
    
    # 调用SystemParametersInfo设置粘滞键
    user32 = ctypes.windll.user32
    user32.SystemParametersInfoW(SPI_SETSTICKYKEYS, ctypes.sizeof(STICKYKEYS), ctypes.byref(sk), 0)
except Exception as e:
    print(f"禁用粘滞键失败: {e}")

# 启用 Windows 键拦截
windows_hook, hook_callback_ref = setup_windows_key_hook()

# 启动服务器通信（排行榜功能）
start_server_communication()

# 主游戏循环
running = True
last_key_time = 0
key_time_out = 1
last_mouse_pos = (0, 0)
new_animal_timer = 0

while running:
    # 检查是否收到服务器关闭指令
    if should_shutdown:
        print("🔴 游戏收到关闭指令，正在退出...")
        running = False
        break
    if game_stage == 3:
        screen.fill(LIGHT_BLUE)
    elif game_stage == 4:
        screen.fill(SKY_BLUE)
    elif game_stage == 5:
        screen.fill((255, 240, 240))  # 浅粉色背景
    elif game_stage == 6:
        screen.fill((240, 248, 255))  # 淡蓝色背景（键盘练习）
    elif game_stage == 7:
        # 第七关背景由翻翻乐游戏自己绘制
        pass
    elif game_stage == 8:
        screen.fill((200, 240, 200))  # 浅绿色背景（弓箭射击）
    elif game_stage == 9:
        screen.fill((255, 215, 0))  # Gold color for win
    elif game_stage == 10:
        screen.fill((255, 250, 200))  # 浅黄色背景（加法运算）
    elif game_stage == 11:
        pass  # 坦克游戏自己处理背景填充
    elif game_stage == 12:
        pass  # 通关界面自己处理背景填充
    else:
        screen.fill((255, 248, 240))
    
    mouse_pos = pygame.mouse.get_pos()
    
    # 关卡切换 (使用 elif 确保顺序执行，防止状态跳跃)
    if score >= LEVEL_1_SCORE_TARGET and game_stage == 1:
        game_stage = 2
        maze_cat_pos = list(MAZE_START)
        maze_complete = False
    elif maze_complete and game_stage == 2:
        game_stage = 3
        generate_animal()
    elif score >= LEVEL_3_SCORE_TARGET and game_stage == 3:
        game_stage = 4
        current_letter_index = 0  # 重置字母索引
        init_letter()
    elif number_correct_count >= NUMBER_TARGET and game_stage == 5:
        game_stage = 6  # 进入第六关
        init_sixth_grade()
    elif sixth_grade_correct_count >= SIXTH_GRADE_TARGET and game_stage == 6:
        game_stage = 7  # 进入第七关（翻翻乐）
        memory_game = MemoryGame()
    # 确保第七关有游戏实例
    elif game_stage == 7 and memory_game is None:
        memory_game = MemoryGame()
    # 第七关完成后进入第八关
    elif memory_game and memory_game.game_won and memory_game.show_win_screen and game_stage == 7:
        if hasattr(memory_game, 'continue_button') and memory_game.continue_button.collidepoint(mouse_pos):
            if pygame.mouse.get_pressed()[0]:
                game_stage = 8
                init_eighth_grade()
                score += memory_game.score_bonus  # 添加翻翻乐的bonus分数
    elif eighth_grade_correct_count >= EIGHTH_GRADE_TARGET and game_stage == 8:
        game_stage = 9
        snake_game = SnakeGame(score)  # 初始化蛇游戏，传入当前分数
    # 确保第九关有蛇游戏实例
    elif game_stage == 9 and snake_game is None:
        snake_game = SnakeGame(score)  # 如果蛇游戏实例不存在，创建一个
    # 第九关完成后进入第十关
    elif snake_game and snake_game.win and game_stage == 9:
        game_stage = 10
        init_tenth_grade()  # 初始化第十关（加法运算）

    # 第十一关：坦克大战状态检查
    elif game_stage == 11 and tank_game_instance is None:
        init_tank_game()    
    
    # 处理Windows消息循环（确保低级键盘钩子正常工作）
    if windows_hook:
        try:
            user32 = ctypes.windll.user32
            msg = ctypes.wintypes.MSG()
            # 处理所有待处理的消息
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except:
            pass
    
    # 事件
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.KEYDOWN:
            # F1+F7组合键退出机制
            if event.key == pygame.K_F1:
                f1_pressed = True
                f1_press_time = pygame.time.get_ticks()
            elif event.key == pygame.K_F7 and f1_pressed:
                # 检查是否在有效时间内
                current_time = pygame.time.get_ticks()
                if current_time - f1_press_time <= COMBO_TIMEOUT:
                    running = False
                f1_pressed = False  # 重置状态
            # 超时重置F1状态
            if f1_pressed and pygame.time.get_ticks() - f1_press_time > COMBO_TIMEOUT:
                f1_pressed = False
            
            # 检测Shift键状态（使用get_pressed()因为事件被钩子拦截）
            keys = pygame.key.get_pressed()
            current_shift_state = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            
            # 检测Shift键按下
            if current_shift_state and not shift_key_state:
                current_time = pygame.time.get_ticks()
                # 检查是否在超时时间内
                if current_time - shift_last_press_time <= SHIFT_TIMEOUT:
                    shift_press_count += 1
                else:
                    # 超时，重置计数
                    shift_press_count = 1
                shift_last_press_time = current_time
                
                # 连续按了三次Shift键
                if shift_press_count >= 3:
                    # 显示提示框
                    font = pygame.font.SysFont("SimHei", 40, bold=True)
                    text = font.render("不允许乱按键盘", True, RED)
                    text_rect = text.get_rect(center=(screen_width // 2, screen_height // 2))
                    
                    # 绘制半透明背景
                    overlay = pygame.Surface((screen_width, screen_height))
                    overlay.set_alpha(180)
                    overlay.fill(BLACK)
                    screen.blit(overlay, (0, 0))
                    
                    # 绘制提示框
                    box_width, box_height = 400, 200
                    box_x, box_y = (screen_width - box_width) // 2, (screen_height - box_height) // 2
                    pygame.draw.rect(screen, WHITE, (box_x, box_y, box_width, box_height), border_radius=10)
                    pygame.draw.rect(screen, RED, (box_x, box_y, box_width, box_height), 3, border_radius=10)
                    
                    # 绘制文字
                    screen.blit(text, text_rect)
                    pygame.display.flip()
                    
                    # 禁用粘滞键
                    try:
                        # 通过注册表禁用粘滞键
                        import winreg
                        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Control Panel\\Accessibility\\StickyKeys", 0, winreg.KEY_SET_VALUE)
                        winreg.SetValueEx(key, "Flags", 0, winreg.REG_SZ, "506")
                        winreg.CloseKey(key)
                    except:
                        pass
                    
                    # 等待3秒，期间忽略所有按键消息
                    start_time = pygame.time.get_ticks()
                    while pygame.time.get_ticks() - start_time < 3000:
                        # 处理事件但忽略所有按键事件
                        for event in pygame.event.get():
                            if event.type == pygame.QUIT:
                                running = False
                                break
                        # 短暂延迟，避免CPU占用过高
                        pygame.time.delay(50)
                    
                    # 重置计数
                    shift_press_count = 0
            
            # 更新Shift键状态
            shift_key_state = current_shift_state
            # 第四关按键
            if game_stage == 4:
                handle_letter_key(event)
            # 第五关按键
            if game_stage == 5:
                handle_number_key(event)
            # 第六关按键
            if game_stage == 6:
                handle_sixth_grade_key(event)
            # 第九关按键
            if game_stage == 9 and snake_game:
                snake_game.handle_events(event)
            # 第十关按键
            if game_stage == 10:
                handle_tenth_grade_key(event)
            # 第十一关：坦克大战按键
            if game_stage == 11:
                handle_tank_game_key(event)
            # 第十二关（通关界面）按键
            if game_stage == 12:
                if event.key == pygame.K_r:
                    # 重新开始游戏 - 重置所有状态
                    # 重新开始游戏
                    restart_full_game()
                    
                elif event.key == pygame.K_ESCAPE:
                    # 退出游戏
                    running = False
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            if game_stage == 3:
                handle_animal_click(event.button)
            elif game_stage == 7 and memory_game:
                memory_game.handle_click(event.pos)
            elif game_stage == 8:
                handle_eighth_grade_mouse_click(event.pos, event.button)
            elif game_stage == 10:
                handle_tenth_grade_mouse_click(event.pos)
        
        if event.type == pygame.MOUSEMOTION:
            if game_stage == 8:
                handle_eighth_grade_mouse_motion(mouse_pos)
            elif game_stage == 10:
                handle_tenth_grade_mouse_motion(mouse_pos)
        
        if event.type == pygame.MOUSEBUTTONUP and game_stage == 8:
            handle_eighth_grade_mouse_up()
        
        if event.type == pygame.USEREVENT + 1:
            # 翻翻乐胜利，显示胜利界面
            if memory_game:
                memory_game.show_win_screen = True
            pygame.time.set_timer(pygame.USEREVENT + 1, 0)  # 停止定时器
        if event.type == pygame.USEREVENT + 2:
            # 坦克玩家重生
            if tank_game_instance and not tank_game_instance.player.alive and tank_game_instance.player.lives > 0:
                tank_game_instance.respawn_player()
            pygame.time.set_timer(pygame.USEREVENT + 2, 0)  # 清除定时器
    
    # 关卡 1
    if game_stage == 1:
        mouse_x, mouse_y = mouse_pos
        if (mouse_x, mouse_y) != last_mouse_pos:
            ear_animation_frame += ear_animation_speed
            tail_animation_frame += tail_animation_speed
            last_mouse_pos = (mouse_x, mouse_y)
        
        ear_offset = math.sin(ear_animation_frame) * 5
        tail_offset_x = math.sin(tail_animation_frame) * 10
        tail_offset_y = math.cos(tail_animation_frame) * 8
        
        pygame.draw.circle(screen, PINK, (mouse_x, mouse_y), animal_radius)
        pygame.draw.circle(screen, LIGHT_PINK, (mouse_x, mouse_y), animal_inner_radius)
        pygame.draw.circle(screen, BLACK, (mouse_x - 15, mouse_y - 10), 8)
        pygame.draw.circle(screen, WHITE, (mouse_x - 18, mouse_y - 13), 3)
        pygame.draw.circle(screen, BLACK, (mouse_x + 15, mouse_y - 10), 8)
        pygame.draw.circle(screen, WHITE, (mouse_x + 12, mouse_y - 13), 3)
        pygame.draw.polygon(screen, BLACK, [(mouse_x, mouse_y), (mouse_x - 5, mouse_y + 5), (mouse_x + 5, mouse_y + 5)])
        pygame.draw.arc(screen, BLACK, (mouse_x - 10, mouse_y + 5, 20, 15), 0, math.pi, 2)
        pygame.draw.ellipse(screen, YELLOW, (mouse_x - 30, mouse_y + 5, 20, 15))
        pygame.draw.ellipse(screen, YELLOW, (mouse_x + 10, mouse_y + 5, 20, 15))
        ear_height = 50 + ear_offset
        pygame.draw.polygon(screen, PINK, [(mouse_x - 40, mouse_y - 30), (mouse_x - 20, mouse_y - ear_height), (mouse_x - 10, mouse_y - 30)])
        pygame.draw.polygon(screen, PINK, [(mouse_x + 40, mouse_y - 30), (mouse_x + 20, mouse_y - ear_height), (mouse_x + 10, mouse_y - 30)])
        pygame.draw.polygon(screen, LIGHT_PINK, [(mouse_x - 35, mouse_y - 35), (mouse_x - 25, mouse_y - ear_height + 5), (mouse_x - 15, mouse_y - 35)])
        pygame.draw.polygon(screen, LIGHT_PINK, [(mouse_x + 35, mouse_y - 35), (mouse_x + 25, mouse_y - ear_height + 5), (mouse_x + 15, mouse_y - 35)])
        tail_points = [
            (mouse_x + 20, mouse_y + 30),
            (mouse_x + 40 + tail_offset_x, mouse_y + 40 + tail_offset_y),
            (mouse_x + 60 - tail_offset_x, mouse_y + 50 - tail_offset_y),
            (mouse_x + 70 + tail_offset_x, mouse_y + 60 + tail_offset_y)
        ]
        pygame.draw.lines(screen, PINK, False, tail_points, 15)
        pygame.draw.circle(screen, LIGHT_PINK, (mouse_x + 70 + tail_offset_x, mouse_y + 60 + tail_offset_y), 8)
        
        if food_alpha < 255:
            food_alpha += food_fade_speed
        if current_food:
            current_food["draw_func"](food_pos, 30, food_alpha)
        
        if check_collision((mouse_x, mouse_y), food_pos):
            score += current_food["score"]
            create_explosion(food_pos[0], food_pos[1], current_food["color"])
            food_pos = generate_food()
        
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第一关：移动鼠标吃食物！", BLACK, (screen_width//2 - 200, 20))
        
        if explosion_active:
            for p in explosion_particles:
                p.update()
                p.draw()
    
    # 关卡 2
    elif game_stage == 2:
        update_maze_cat_pos()
        draw_maze()
        draw_maze_cat(maze_cat_pos)
        draw_text(f"分数：{score}", BLACK, (20, 20))
        if check_maze_finish(maze_cat_pos):
            draw_text("迷宫通关！进入下一关...", GREEN, (screen_width//2 - 200, screen_height//2), big_font)
            maze_complete = True
            create_confetti(MAZE_FINISH[0], MAZE_FINISH[1], 200)
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 3
    elif game_stage == 3:
        check_mouse_hover_animal()
        draw_animal()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第三关：按提示点击左键/右键！", BLACK, (screen_width//2 - 250, 20), prompt_font)
        if interaction_complete:
            new_animal_timer += 1
            if new_animal_timer >= 60:
                generate_animal()
                new_animal_timer = 0
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 4
    elif game_stage == 4:
        update_letter()
        draw_letter()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第四关：下落时即可按键！", BLACK, (screen_width//2 - 200, 20), prompt_font)
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 5（数字下落）
    elif game_stage == 5:
        update_number()
        draw_number()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第五关：按下键盘上闪烁的数字！", BLACK, (screen_width//2 - 220, 20), prompt_font)
        # 显示剩余次数
        remaining = NUMBER_TARGET - number_correct_count
        draw_text(f"还需正确输入：{remaining} 次", BLACK, (screen_width//2 - 150, 70), small_font)
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 6（键盘练习）
    elif game_stage == 6:
        screen.fill((240, 248, 255))  # 淡蓝色背景
        update_sixth_grade()
        draw_sixth_grade()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第六关：键盘字母练习！", BLACK, (screen_width//2 - 180, 20), prompt_font)
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 7（翻翻乐）
    elif game_stage == 7:
        # 先填充背景（确保清除之前的内容）
        screen.fill(FFL_LIGHT_GREEN)
        
        if memory_game:
            # 检查重新开始按钮点击
            if pygame.mouse.get_pressed()[0]:
                memory_game.handle_restart_click(mouse_pos)
            
            memory_game.update()
            memory_game.draw(screen)
            
            # 绘制粒子效果
            for p in confetti_particles:
                p.update()
                p.draw()
    
    # 关卡 8（弓箭射击）
    elif game_stage == 8:
        update_wolf()
        update_arrow()
        check_arrow_hit()
        draw_eighth_grade()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 9（贪吃蛇）
    elif game_stage == 9:
        # 清除背景
        screen.fill((240, 255, 240))  # 淡绿色背景
        if snake_game:
            snake_game.update()
            snake_game.draw(screen)
            # 如果蛇游戏胜利，更新全局分数
            if snake_game.win:
                score = snake_game.score
        # 绘制粒子效果
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 10（加法运算）
    elif game_stage == 10:
        screen.fill((255, 250, 200))  # 浅黄色背景
        draw_tenth_grade()
        draw_text(f"分数：{score}", BLACK, (20, 20))
        draw_text("第十关：20 以内加法运算！", BLACK, (screen_width//2 - 180, 20), prompt_font)
        for p in confetti_particles:
            p.update()
            p.draw()
    
    # 关卡 11（坦克大战）
    elif game_stage == 11:
        if tank_game_instance:
            update_tank_game()
            draw_tank_game()
            
            # 显示全局分数和排行榜
            draw_text(f"总分数：{score}", BLACK, (screen_width - 200, 20), small_font)
            
            # 如果坦克游戏胜利或失败，显示提示
            if tank_game_instance.game_won:
                medium_font = get_font('SimHei', 50)
                draw_text("按 C 键进入最终通关", GREEN, (screen_width//2 - 180, screen_height - 50), medium_font)
            elif tank_game_instance.game_over:
                medium_font = get_font('SimHei', 50)
                draw_text("按 R 键重新开始", RED, (screen_width//2 - 150, screen_height - 50), medium_font)
        # 绘制排行榜
        draw_leaderboard()
    
    # 关卡 12（最终通关界面）
    elif game_stage == 12:
        # 绘制通关庆祝界面
        screen.fill((255, 215, 0))  # 金色背景
        
        # 绘制彩带粒子效果
        for p in confetti_particles:
            p.update()
            p.draw()
        
        # 如果没有足够的粒子，持续生成
        if len(confetti_particles) < 200:
            create_confetti(random.randint(0, screen_width), random.randint(0, screen_height), 50)
        
        # 绘制通关文字
        big_font = get_font('SimHei', 80)
        medium_font = get_font('SimHei', 50)
        small_font = get_font('SimHei', 35)
        
        # 标题
        title_text = big_font.render("🎉 恭喜通关！🎉", True, DARK_GREEN)
        title_rect = title_text.get_rect(center=(screen_width//2, screen_height//2 - 150))
        screen.blit(title_text, title_rect)
        
        # 副标题
        subtitle_text = medium_font.render("你完成了所有关卡！", True, BLACK)
        subtitle_rect = subtitle_text.get_rect(center=(screen_width//2, screen_height//2 - 50))
        screen.blit(subtitle_text, subtitle_rect)
        
        # 显示最终分数
        score_text = medium_font.render(f"最终分数：{score}", True, TANK_RED)
        score_rect = score_text.get_rect(center=(screen_width//2, screen_height//2 + 30))
        screen.blit(score_text, score_rect)
        
        # 显示坦克关卡得分
        if tank_level_score > 0:
            tank_score_text = medium_font.render(f"坦克大战得分：{tank_level_score}", True, TANK_BLUE)
            tank_score_rect = tank_score_text.get_rect(center=(screen_width//2, screen_height//2 + 90))
            screen.blit(tank_score_text, tank_score_rect)
        
        # 操作提示
        hint_text = small_font.render("按 R 键重新开始游戏", True, BLACK)
        hint_rect = hint_text.get_rect(center=(screen_width//2, screen_height//2 + 160))
        screen.blit(hint_text, hint_rect)
        
        hint_text2 = small_font.render("按 ESC 键退出游戏", True, BLACK)
        hint_rect2 = hint_text2.get_rect(center=(screen_width//2, screen_height//2 + 210))
        screen.blit(hint_text2, hint_rect2)

        # 绘制排行榜
        draw_leaderboard()
    
    # 绘制排行榜（其他关卡）
    else:
        draw_leaderboard()
    
    # 绘制排行榜（所有关卡都显示）
    draw_leaderboard()
    
    pygame.display.flip()
    clock.tick(60)

# 游戏退出前卸载 Windows 键钩子
uninstall_windows_key_hook(windows_hook, hook_callback_ref)

# 关闭服务器socket连接
if client_socket:
    try:
        client_socket.close()
        print("✅ 服务器连接已关闭")
    except Exception as e:
        print(f"⚠️ 关闭连接失败: {e}")
# 如果是因为收到关闭指令而退出，显示提示
if should_shutdown:
    print("🔴 程序已根据服务器指令关闭")

pygame.quit()
sys.exit()