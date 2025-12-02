import pygame

# 全角色必有屬性
class Character:
    def __init__(self, name, color, start_x, start_y, speed=10, attack_range=70, max_health=100):
        self.name = name  # 角色名稱
        self.color = color  # 角色顏色
        self.speed = speed
        self.x = start_x  # 角色 x 座標
        self.y = start_y  # 角色 y 座標
        self.size = 50  # 角色的大小，預設為 50x50 的方形
        self.target_x = start_x
        self.target_y = start_y
        self.attack_range = attack_range  # 攻擊範圍
        self.max_health = max_health  # 角色血量
        self.health = max_health  # 當前血量

    def draw(self, screen, position=None):
        x, y = position
        # 為角色的繪製邏輯
        pygame.draw.circle(screen, (255, 0, 0), (x, y), 20)

    def draw_attack_range(self, screen, position):
        """繪製攻擊範圍"""
        pygame.draw.circle(screen, (255, 255, 255), position, self.attack_range, 2)  # 2 為線條粗細    

    def draw_health_bar_and_name(self, screen, position):
        """繪製角色上方的血條"""
        x, y = position
        bar_width = 80
        bar_height = 7
        hp_percent = self.health / self.max_health

        # 繪製血條背景
        pygame.draw.rect(screen, (128, 128, 128), (x - bar_width // 2, y - 40, bar_width, bar_height))
                                                   # 將血條的左邊界與角色中心對齊，這樣血條居中。            
        # 繪製當前血量
        pygame.draw.rect(screen, (255, 0, 0), (x - bar_width // 2, y - 40, int(bar_width * hp_percent), bar_height))

        # 顯示名字
        font = pygame.font.Font(None, 20)  # 字體大小為 20
        name_surface = font.render(self.name, True, (255, 255, 255))  # 白色文字
        name_rect = name_surface.get_rect(center=(x, y - 48))  # 名字在血條上方
        screen.blit(name_surface, name_rect)

    def update_health(self, new_health):
        """更新角色的血量"""
        self.health = new_health

# 戰士
class Warrior(Character):
    def __init__(self, start_x, start_y):
        super().__init__('warrior', (255,0,0), start_x, start_y, attack_range=150, max_health=100)
        self.attack_damage = 34
        self.speed = 9
# 法師
class Mage(Character):
    def __init__(self, start_x, start_y):
        super().__init__('Mage', (0, 0, 255), start_x, start_y, attack_range=190, max_health=100)
        self.attack_damage = 20
        self.speed = 5
# 射手
class Archer(Character):
    def __init__(self, start_x, start_y):
        super().__init__('Archer', (0, 255, 0), start_x, start_y, attack_range=230, max_health=100)
        self.attack_damage = 10
        self.speed = 3


