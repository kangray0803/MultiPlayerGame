import pygame
import time
import json
import socket
import json
import threading
import sys
from characters import Warrior, Mage, Archer

# 網路設定
server_ip = "10.6.2.27"
server_port = 12345
buffer_size = 1024
client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
user_name = ""  #名稱
client_socket.sendto(json.dumps({"name": user_name}).encode(), (server_ip, server_port))

characters = [Warrior(550, 200), Mage(550, 200), Archer(550, 200)]# 玩家角色
spawn_points = {  # 預設的紅藍方出生位置
    "red": (560, 150),
    "blue": (560, 1760)
}

other_positions = {}
chat_messages = []

def listen_to_server():
    global other_positions, chat_messages, target_name, characters
    while True:
        try:
            response, _ = client_socket.recvfrom(buffer_size)
            data = json.loads(response.decode())  # 解析來自伺服器的訊息
            
            # 更新其他玩家的位置
            if "positions" in data:
                other_positions = data["positions"]
            
            # 如果是隊伍分配的消息，直接更新角色位置
            if data.get("action") == "team_assigned":
                if "team" in data and "spawn_point" in data:
                    assigned_team = data["team"]
                    spawn_point = data["spawn_point"]
                    x, y = spawn_point["x"], spawn_point["y"]
                    print(f"接收到隊伍: {assigned_team}，初始化位置: ({x}, {y})")
                    
                    # 根據隊伍來設置角色的初始化位置
                    for character in characters:
                        character.x, character.y = x, y  # 更新角色位置
                    print(f"角色位置已初始化為 ({x}, {y})")

            if "action" in data and isinstance(data["action"], dict):
                if data["action"].get("action") == "update_health":
                    target_name = data["action"]["target"]
                    new_hp = data["action"]["new_hp"]
                    print(f"{target_name} 血量更新為: {new_hp}")

                elif data["action"].get("action") == "character_dead":
                    target_name = data["action"]["target"]
                    print(f"{target_name} 已死亡")

                elif data["action"].get("action") == "character_respawned":
                    target_name = data["action"]["target"]
                    new_position = data["action"]["new_position"]
                    new_hp = data["action"]["hp"]
                    print(f"{target_name} 已重生於 {new_position}，血量恢復為 {new_hp}")

                    # 如果是自己，則更新角色的位置和血量
                    if target_name == selected_character.name:
                        for character in characters:
                            character.x, character.y = new_position["x"], new_position["y"]
                            character.hp = new_hp        

            # 處理聊天訊息
            if "message" in data and data["message"]:
                chat_messages.append(f"{data['sender']}: {data['message']}")

        except Exception as e:
            print("Error:", e)
            break

# 啟動伺服器接
threading.Thread(target=listen_to_server, daemon=True).start()

FPS = 60
width, height = 1920, 1080
WHITE = (255, 255, 255)
background_color = (0, 0, 128)
menu_options = ["1 vs 1", "2 vs 2", "3 vs 3"]  #模式選像

camera_x, camera_y = 0, 0

pygame.init()  #初始化
pygame.mixer.init()  
background_music_path = "D:\自製多人對戰\背景音樂bgm.mp3"  # 音樂路徑
pygame.mixer.music.load(background_music_path)  # 加載背景音樂
screen_info = pygame.display.Info()  # 獲取螢幕資訊
# 螢幕寬度和高度
screen_width = screen_info.current_w
screen_height = screen_info.current_h
screen = pygame.display.set_mode((screen_width, screen_height), pygame.FULLSCREEN)  #遊戲視窗大小
clock = pygame.time.Clock()  
menu_font = pygame.font.Font(None, 120)  # 預設字體或其他字體

# 更新攝影機偏移量
def update_camera(screen_width, screen_height):
    global camera_x, camera_y
    # 讓攝影機跟隨玩家的位置
    camera_x = selected_character.x - screen_width // 2
    camera_y = selected_character.y - screen_height // 2

#進遊戲畫面(遊戲名稱)
font_path = "YujiMai-Regular.ttf"  # `None` 使用預設字型
font = pygame.font.Font(font_path, 120)  #120 是字型大小
game_title = "Rise of Champions"  # 遊戲名稱
def create_gradient_surface(size, color1, color2):
    """生成漸層背景 Surface，從 color1 漸變到 color2"""
    width, height = size  # 取得漸層背景的寬和高
    gradient = pygame.Surface(size, pygame.SRCALPHA)  # 創建指定大小的 Surface 物件，加入 SRCALPHA 支持透明度
    for y in range(height):  # 遍歷每一個垂直方向上的像素行
        ratio = y / height  # 計算當前行相對於總高度的比例 (0 到 1)
        r = int(color1[0] * (1 - ratio) + color2[0] * ratio)  # 根據比例計算紅色分量的線性插值
        g = int(color1[1] * (1 - ratio) + color2[1] * ratio)  # 根據比例計算綠色分量的線性插值
        b = int(color1[2] * (1 - ratio) + color2[2] * ratio)  # 根據比例計算藍色分量的線性插值
        pygame.draw.line(gradient, (r, g, b), (0, y), (width, y))  # 在當前行畫一條橫線，顏色為計算出的漸層顏色
    return gradient  # 返回生成的漸層 Surface
# 創建漸層背景
title_surface = font.render(game_title, True, WHITE)  # 渲染遊戲名稱的文字 Surface，文字顏色為白色
title_rect = title_surface.get_rect(center=(screen_width // 2+50, screen_height // 2))  # 計算文字 Surface 的矩形範圍，並將其中心設置為畫面中央
gradient_surface = create_gradient_surface(  # 創建與文字大小相同的漸層背景 Surface
    title_rect.size,  # 漸層背景的大小
    (255, 0, 0),  # 起始顏色為紅色
    (0, 0, 0)   # 結束顏色為藍色
)
# 將文字作為遮罩應用到漸層背景上
gradient_surface.blit(title_surface, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

shadow_surface = font.render(game_title, True, (0, 0, 0))  # 黑色陰影
shadow_rect = title_rect.copy()
shadow_rect.topleft = (title_rect.left + 5, title_rect.top + 5)  # 向右下偏移

with open("map.json", "r") as file:
    map_data = json.load(file)["map"]

def draw_map(screen, map_data, tile_size, camera_x, camera_y):
    for row_index, row in enumerate(map_data):
        for col_index, tile in enumerate(row):
            # 根據攝影機偏移量計算顯示位置
            x = col_index * tile_size - camera_x
            y = row_index * tile_size - camera_y
            if tile == 1:  # 障礙物
                pygame.draw.rect(screen, (128, 128, 128), (x, y, tile_size, tile_size))
            elif tile == 0:  # 草地
                pygame.draw.rect(screen, (0, 128, 0), (x, y, tile_size, tile_size))
            elif tile == 3:  # 路
                pygame.draw.rect(screen, (102, 51, 0), (x, y, tile_size, tile_size))

# 處理攻擊的函數
def handle_attack(selected_character):
    # 發送攻擊請求到伺服器
    message = {
        "action": "attack",
        "attacker": selected_character.name,
        "damage": selected_character.attack_damage,  # 本地計算傷害值，伺服器仍會驗證
        "range": selected_character.attack_range,
        "position_x": selected_character.x,
        "position_y": selected_character.y,
    }
    client_socket.sendto(json.dumps(message).encode(), (server_ip, server_port))

#遊戲主循環
running = True
show_init = True

show_title = True  # 標題
show_menu = True  # 模式
show_map = False  # 地圖
show_character_selection = False  # 角色選擇畫面
show_name_input = False  # 顯示取名字畫面

show_attacking = False  # 攻擊
attack_duration = 0.3  # 攻擊範圍顯示時間 (秒)
attack_start_time = 0

tile_size = 80  # 格子大小

selected_option = 0  #目前選擇模式
selected_character = None  # 選擇的角色

title_start_time = time.time()  # 標題顯示幾秒
while running:
    clock.tick(FPS)  #這行一秒之內只能被執行FPS次

    # 接收來自伺服器的數據
    try:
        data = client_socket.recv(False)
        if data:
            received_data = json.loads(data.decode())
            other_positions = received_data.get("positions", {})
    except Exception as e:
        print(f"Error receiving data: {e}")
        continue

    #取得輸入
    for event in pygame.event.get():
        # 退出
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            # 發送退出訊息給伺服器
            leave_message = json.dumps({"action": "leave"}).encode()
            client_socket.sendto(leave_message, (server_ip, server_port))
            running = False

        for client, pos in other_positions.items():
            if pos["name"] == user_name and pos["hp"] > 0:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # 左鍵點擊
                    if selected_character:
                        if show_map:
                            # 記錄攻擊
                            show_attacking = True
                            attack_start_time = time.time()
                            handle_attack(selected_character)             

        if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
            if(show_map == True):
                message = input("Enter message: ")
                client_socket.sendto(json.dumps({"message": message}).encode(), (server_ip, server_port))    

        # 模式選擇
        if show_menu:    
            if event.type == pygame.MOUSEBUTTONDOWN and show_menu:
                mouse_x, mouse_y = event.pos  #取得鼠標位置
                for i, option in enumerate(menu_options):
                    option_rect = menu_font.render(option, True, WHITE).get_rect(center=(screen_width // 2, screen_height // 2 + i * 70))
                    if option_rect.collidepoint(mouse_x, mouse_y):  # 檢查是否有點擊到選項
                        selected_option = i
                        show_menu = False
                        show_character_selection = True

        # 處理角色選擇
        elif show_character_selection:
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_x, mouse_y = event.pos
                for i, character in enumerate(characters):
                    option_rect = pygame.Rect(screen_width // 2 - 100, 200 + i * 70, 200, 50)
                    if option_rect.collidepoint(mouse_x, mouse_y):
                        selected_character = character
                        show_character_selection = False
                        show_map = True
                        selected_character.name = user_name  # 設置角色名字            

    if show_map and selected_character:
        keys = pygame.key.get_pressed()
        next_x, next_y = selected_character.x, selected_character.y
        if keys[pygame.K_w]:
            next_y -= selected_character.speed
        if keys[pygame.K_s]:
            next_y += selected_character.speed
        if keys[pygame.K_a]:
            next_x -= selected_character.speed
        if keys[pygame.K_d]:
            next_x += selected_character.speed
        # 計算角色下一步的格子
        next_tile_x = next_x // tile_size
        next_tile_y = next_y // tile_size

        # 確保角色不會移動到牆壁上
        if 0 <= next_tile_x < len(map_data[0]) and 0 <= next_tile_y < len(map_data):
            if map_data[next_tile_y][next_tile_x] != 1:  # 如果不是牆壁
                selected_character.x = next_x
                selected_character.y = next_y

        # 更新攝影機的位置
        update_camera(screen_width, screen_height)         

        client_socket.sendto(json.dumps({"name":selected_character.health}).encode(), (server_ip, server_port)) 

        # 將玩家位置傳給伺服器
        client_socket.sendto(
            json.dumps({"position": {"x": selected_character.x, "y": selected_character.y}}).encode(),
            (server_ip, server_port),
        )
        #print(f"Sent position to server: x={selected_character.x}, y={selected_character.y}")

    if show_map:    
        # 顯示聊天訊息
        font = pygame.font.Font(None, 30)
        for i, message in enumerate(chat_messages[-5:]):  # 顯示最後 5 條訊息
            text = font.render(message, True, WHITE)
            screen.blit(text, (10, screen_height - 20 * (5 - i)))            

    # 繪製角色，確保在角色移動後更新
    if show_map and selected_character:
        # 繪製玩家角色
        selected_character.draw(screen, position=(selected_character.x, selected_character.y))           

    # 滑鼠移動偵測，模式選項變亮
    if show_menu:
        mouse_x, mouse_y = pygame.mouse.get_pos()
        selected_option = -1  # 預設無高亮選項
        for i, option in enumerate(menu_options):
            option_rect = menu_font.render(option, True, WHITE).get_rect(
                center=(screen_width // 2, screen_height // 2 + i * 70)
            )
            if option_rect.collidepoint(mouse_x, mouse_y):  # 滑鼠在某選項上
                selected_option = i                  
    
    #畫面顯示     
    screen.fill(background_color)  # screen 填滿顏色(r, g, b)

    if show_title:
        # 顯示遊戲名稱並檢查顯示時間是否超過3秒
        current_time = time.time()
        if current_time - title_start_time > 3:
            show_title = False
            show_menu = True
            show_name_input = True
            pygame.mixer.music.play(loops=-1)  # 開始播放音樂（無限循環）
        else:
            # 繪製標題畫面
            screen.blit(gradient_surface, title_rect.topleft)  # 顯示漸層背景
            screen.blit(shadow_surface, shadow_rect.topleft)  # 顯示陰影
            screen.blit(title_surface, title_rect)  # 顯示遊戲名稱

    elif show_name_input:
        # 顯示取名畫面
        font = pygame.font.Font(None, 60)
        prompt = font.render("Enter Your Name: ", True, WHITE)  # 提示文字
        name_surface = font.render(user_name, True, WHITE)  # 玩家輸入的名字
       
        # 設置文字位置
        prompt_rect = prompt.get_rect(center=(screen_width // 2, screen_height // 2 - 40))
        name_rect = name_surface.get_rect(center=(screen_width // 2, screen_height // 2 + 40))

        # 繪製到螢幕
        screen.blit(prompt, prompt_rect)
        screen.blit(name_surface, name_rect)

        # 檢查事件輸入
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    if user_name.strip():  # 確保名字非空
                        # 發送名字到伺服器
                        client_socket.sendto(json.dumps({"name": user_name}).encode(), (server_ip, server_port))
                        print(f"Sent name to server: {user_name}")  # Debug 打印
                        show_name_input = False
                        show_menu = True
                elif event.key == pygame.K_BACKSPACE:
                    user_name = user_name[:-1]
                else:
                    user_name += event.unicode

    elif show_menu:
        # 顯示選單選項
        for i, option in enumerate(menu_options):
            if i == selected_option:
                option_surface = menu_font.render(option, True, (255, 255, 0))  # 選中顯示黃色
            else:
                option_surface = menu_font.render(option, True, WHITE)  # 其他顯示白色
            option_rect = option_surface.get_rect(center=(screen_width // 2, screen_height // 2 + i * 70))
            screen.blit(option_surface, option_rect)  

    elif show_character_selection:
        screen.fill(background_color)  # 清空背景
        # 顯示角色選擇
        for i, character in enumerate(characters):
            color = character.color
            option_surface = pygame.font.Font(None, 50).render(character.name, True, color)
            option_rect = option_surface.get_rect(center=(screen_width // 2, 200 + i * 70))
            screen.blit(option_surface, option_rect)        

    elif show_map:
        draw_map(screen, map_data, tile_size, camera_x, camera_y)

        # 繪製其他玩家
        for client, pos in other_positions.items():
            #print("Received other_positions:", other_positions)  # debug
            hp = pos.get("hp", 100)  # 當前血量
            if pos["name"] == user_name:  # 跳過自身玩家
                continue
            if "x" in pos and "y" in pos:
                x, y = pos["x"], pos["y"]
                # 將座標根據攝影機偏移調整
                screen_x = x - camera_x
                screen_y = y - camera_y
                
                # 繪製其他玩家的角色為圓形
                pygame.draw.circle(screen, (255, 0, 0), (screen_x, screen_y), 20)
                # 繪製玩家名稱
                font = pygame.font.Font(None, 20)
                name_surface = font.render(pos.get("name"), True, WHITE)
                name_rect = name_surface.get_rect(center=(x - camera_x + 25, y - camera_y - 28))
                screen.blit(name_surface, (screen_x-5, screen_y - 55))
                #print("Other positions:", other_positions)
                # 繪製血量條
                bar_width = 80
                bar_height = 7  # 血量條高度
                hp_percent = max(hp, 0) / 100  # 血量百分比，確保最小為 0
                current_bar_width = bar_width * hp_percent
                # 血量條位置
                bar_x = screen_x - bar_width // 2  # 血量條置中
                bar_y = screen_y - 35  # 角色上方一點位置
                # 繪製背景條（灰色）
                pygame.draw.rect(screen, (128, 128, 128), (bar_x, bar_y, bar_width, bar_height))

                # 繪製當前血量條（綠色）
                pygame.draw.rect(screen, (0, 255, 0), (bar_x, bar_y, current_bar_width, bar_height))
            else:
                print(f"Invalid position data for {client}: {pos}")

        if selected_character:
            selected_character.draw(screen, position=(screen_width//2, screen_height//2))  # 角色始終固定在螢幕中心
            for client, pos in other_positions.items():  # 更新自己血量
                if pos["name"] == user_name:
                    selected_character.update_health(pos["hp"])
            selected_character.draw_health_bar_and_name(screen, position=(screen_width // 2, screen_height // 2))  # 顯示自己血量和名字

            # 繪製攻擊範圍
        if show_attacking:
            if time.time() - attack_start_time < attack_duration:
                selected_character.draw_attack_range(screen, position=(screen_width // 2, screen_height // 2))
            else:
                show_attacking = False      

    pygame.display.update()

client_socket.close()
pygame.quit()
sys.exit(0)