import math
import time
import pygame

class Soldiers:
    next_id = 0  # 生成唯一id
    def __init__(self, team, x, y, target_x, target_y, speed, hp, attack):
        self.team = team  # 小兵的陣營：紅或藍
        self.id = Soldiers.next_id  
        Soldiers.next_id += 1  # 自增，為下一個小兵準備
        self.x = x  # 當前位置 x
        self.y = y  # 當前位置 y
        self.target_x = target_x  # 目標位置 x
        self.target_y = target_y  # 目標位置 y
        self.speed = speed  # 移動速度
        self.hp = hp  # 血量
        self.attack = attack  # 攻擊力
        self.attack_range = 50
        self.last_attack_time = 0
        self.attack_cooldown = 1.5
        self.max_hp = hp  # 保存最大血量，用於計算血量百分比

    def move(self):
        # 計算方向向量
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance = math.sqrt(dx ** 2 + dy ** 2)
        if distance == 0:  # 已經抵達目標
            return

        # 單位化方向向量
        direction_x = dx / distance
        direction_y = dy / distance

        # 更新位置
        self.x += direction_x * self.speed
        self.y += direction_y * self.speed

    def is_dead(self):
        return self.hp <= 0

    def can_attack(self, other):
        distance = math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)
        return distance <= self.attack_range

    def attack_target(self, other):
        current_time = time.time()
        if current_time - self.last_attack_time >= self.attack_cooldown:
            other.hp -= self.attack
            self.last_attack_time = current_time
            print(f"{self.id}號 {self.team} 小兵攻擊！造成 {self.attack} 點傷害！")

    def draw(self, screen, camera_x, camera_y):
        # 計算畫面上的位置
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        # 繪製小兵
        color = (255, 0, 0) if self.team == "red" else (0, 0, 255)
        pygame.draw.circle(screen, color, (int(screen_x), int(screen_y)), 10)

        # 繪製血量條
        bar_width = 50
        bar_height = 5
        hp_percent = max(self.hp, 0) / self.max_hp
        current_bar_width = bar_width * hp_percent
        bar_x = screen_x - bar_width // 2
        bar_y = screen_y - 20

        # 背景條
        pygame.draw.rect(screen, (128, 128, 128), (bar_x, bar_y, bar_width, bar_height))
        # 血量條
        pygame.draw.rect(screen, (0, 255, 0), (bar_x, bar_y, current_bar_width, bar_height))

class SoldiersManager:
    def __init__(self):
        self.soldiers = []  # 存放所有小兵的列表

    def spawn_soldiers(self, team, spawn_x, spawn_y, target_x, target_y):
        # 根據參數生成小兵
        speed = 2  # 速度
        hp = 50
        attack = 4
        soldiers = Soldiers(team, spawn_x, spawn_y, target_x, target_y, speed, hp, attack)
        self.soldiers.append(soldiers)

    def update_soldiers(self):
        # 更新所有小兵的位置
        for soldiers in self.soldiers:
            soldiers.move()

        # 移除死亡小兵
        self.soldiers = [soldiers for soldiers in self.soldiers if not soldiers.is_dead()]

    def handle_combat(self):
        # 紅藍雙方的小兵互相攻擊
        for soldier in self.soldiers:
            for other in self.soldiers:
                if soldier.team != other.team and soldier.can_attack(other):
                    soldier.attack_target(other)

    def draw(self, screen, camera_x, camera_y):
        for soldier in self.soldiers:
            soldier.draw(screen, camera_x, camera_y)

    def print_soldiers_status(self):
        for soldiers in self.soldiers:
            print(f"[{soldiers.team} 小兵, ID: {soldiers.id}] 位置: ({soldiers.x:.2f}, {soldiers.y:.2f}), 血量: {soldiers.hp}")

    def get_all_soldiers(self):
        return [
            {
                "id": soldier.id,
                "team": soldier.team,
                "x": soldier.x,
                "y": soldier.y,
                "hp": soldier.hp
            }
            for soldier in self.soldiers
        ]

class SoldiersSystem:
    def __init__(self):
        self.soldiers_manager = SoldiersManager()
        self.spawn_timer = time.time()  # 用於控制每波小兵的生成間隔
        self.spawn_interval = 5  # 每波小兵生成的間隔（例如 5 秒）
        self.spawned_soldiers_count = 0  # 控制每波小兵的數量
        self.spawn_wave_timer = time.time()  # 記錄生成小兵的時間

    def update(self):
        # 更新小兵邏輯
        self.soldiers_manager.update_soldiers()
        self.soldiers_manager.handle_combat()

        # 檢查是否達到生成新一波小兵的時間間隔
        current_time = time.time()
        if current_time - self.spawn_timer >= self.spawn_interval:  # 每 30 秒生成一波
            self.spawn_wave()  # 開始生成小兵
            self.spawn_timer = current_time  # 重置波次計時器

    def spawn_wave(self):
        current_time = time.time()
        # 每波生成 3 隻小兵，並且每隔 1 秒生成一隻
        if self.spawned_soldiers_count < 3:
            # 確保時間間隔已到，再生成下一隻兵
            if current_time - self.spawn_wave_timer >= 1:  # 每秒生成一隻小兵
                red_spawn = (560, 150)
                blue_spawn = (560, 1760)
                target_red = (560, 1760)
                target_blue = (560, 150)

                # 生成小兵
                self.soldiers_manager.spawn_soldiers("red", *red_spawn, *target_red)
                self.soldiers_manager.spawn_soldiers("blue", *blue_spawn, *target_blue)

                self.spawn_wave_timer = current_time  # 更新生成時刻
                self.spawned_soldiers_count += 1  # 增加生成計數
                print(f"第 {self.spawned_soldiers_count} 隻小兵已生成")
        else:
            # 一波小兵已生成，重置計數器
            self.spawned_soldiers_count = 0
            print("一波小兵已生成")


    def get_soldiers(self):
        # 返回目前所有的小兵
        return self.soldiers_manager.soldiers
