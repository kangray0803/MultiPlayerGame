import socket
import json
import math
import random
import time
import threading
from soldiers import SoldiersSystem, SoldiersManager

soldiers_manager = SoldiersManager()
soldiers_system = SoldiersSystem()  # 初始化小兵邏輯
spawn_points = {  # 出生點
    "red": (560, 150),
    "blue": (560, 1760)
}
# 新玩家連線時分配陣營
def assign_team(positions):
    red_count = len([p for p in positions.values() if p.get("team") == "red"])
    blue_count = len([p for p in positions.values() if p.get("team") == "blue"])
    if red_count < blue_count:
        return "red"
    elif blue_count < red_count:
        return "blue"
    else:
        return random.choice(["red", "blue"])

def send_team_assignment(server_socket, client_address, assigned_team):
    try:
        spawn_x, spawn_y = spawn_points[assigned_team]
        data = {
            "action": "team_assigned",
            "team": assigned_team,
            "spawn_point": {"x": spawn_x, "y": spawn_y}
        }
        server_socket.sendto(json.dumps(data).encode(), client_address)
    except Exception as e:
        print(f"發送訊息給 {client_address} 時發生錯誤: {e}")

def broadcast_soldiers_positions(server_socket, clients, soldiers_manager):
    # 從 SoldiersManager 中獲取所有小兵的狀態
    soldiers = soldiers_manager.get_all_soldiers()
    soldier_positions = [
        {
            "id": soldier.id,
            "team": soldier.team,
            "x": soldier.x,
            "y": soldier.y,
            "hp": soldier.hp,
        }
        for soldier in soldiers
    ]
    # 向所有客戶端廣播小兵位置
    for client_address in clients:
        try:
            server_socket.sendto(json.dumps({
                "action": "update_soldiers_positions",
                "soldiers": soldier_positions
            }).encode(), client_address)
        except Exception as e:
            print(f"向 {client_address} 發送小兵位置時出錯: {e}")

# 廣播位置更新和血量更新給所有玩家（包括自己）
def broadcast_to_all_clients(server_socket, clients, action, additional_data=None):
    for client_address in clients.keys():
            # 構建廣播數據
            data = {
                "action": action,  # 根據調用時動態傳入的 action
                "sender": "server",  # 發送者為伺服器
                **(additional_data or {})  # 合併額外的數據
            }
            print(f"即將廣播的數據: {data}")
            server_socket.sendto(json.dumps(data).encode(), client_address)

def handle_attack(message, server_socket, clients, positions):
    attacker = message["attacker"]
    damage = message["damage"]
    attack_range = message["range"]
    attack_center = {"x": message["position_x"], "y": message["position_y"]}
    print(f"攻擊者: {attacker}, 傷害: {damage}, 範圍: {attack_range}, 攻擊位置: {attack_center}")

    # 檢查攻擊範圍內的所有玩家
    for client_address, client_name in clients.items():
        if client_name == attacker:
            continue  # 跳過攻擊者自己
        
        target_position = positions.get(client_address, None)
        if target_position is None:
            continue  # 如果找不到目標玩家的位置信息，跳過

        distance = calculate_distance(attack_center, target_position)  # 計算攻擊範圍內的玩家
        if distance <= attack_range:  # 如果玩家在攻擊範圍內
            old_hp = target_position["hp"]
            target_position["hp"] = max(0, target_position["hp"] - damage)
            new_hp = target_position["hp"]
            print(f"{attacker} 攻擊了 {client_name}, 之前血量: {old_hp}, 新血量: {new_hp}")

            if new_hp == 0:
                print(f"{client_name} 已死亡")
                # 廣播角色死亡消息
                broadcast_to_all_clients(server_socket, clients, {
                    "action": "character_dead",
                    "target": client_name,
                })

                # 開始倒計時 5 秒重生
                def respawn():
                    time.sleep(5)
                    team = target_position["team"]
                    spawn_x, spawn_y = spawn_points[team]
                    target_position.update({"x": spawn_x, "y": spawn_y, "hp": 100})
                    print(f"{client_name} 已重生在出生點")
                    # 廣播角色復活消息
                    broadcast_to_all_clients(server_socket, clients, {
                        "action": "character_respawned",
                        "target": client_name,
                        "new_position": {"x": spawn_x, "y": spawn_y},
                        "hp": 100,
                    })

                # 啟動重生邏輯
                threading.Thread(target=respawn).start()

            # 發送更新後的血量資訊給所有客戶端
            updated_data = {
                "action": "update_health",
                "target": client_name,
                "new_hp": new_hp
            }
            # 廣播血量更新給所有客戶端，包括自己
            broadcast_to_all_clients(server_socket, clients, updated_data)

def calculate_distance(pos1, pos2):
    """計算兩個玩家之間的距離"""
    return math.sqrt((pos2["x"] - pos1["x"]) ** 2 + (pos2["y"] - pos1["y"]) ** 2)

def start_server():
    server_ip = "10.6.2.27"
    server_port = 12345
    buffer_size = 1024

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((server_ip, server_port))
    print(f"伺服器已啟動，地址為 {server_ip}:{server_port}")

    clients = {}  # 儲存客戶端的名稱與地址
    positions = {}  # 儲存客戶端的位置和血量

    while True:
        soldiers_system.update()  # 更新小兵邏輯
        broadcast_soldiers_positions(server_socket, clients, soldiers_manager)# 廣播所有小兵位置
        soldiers_manager.get_all_soldiers()  # 顯示小兵的資訊

        message, client_address = server_socket.recvfrom(buffer_size)
        try:
            data = json.loads(message.decode())
        except json.JSONDecodeError:
            print(f"收到無效的 JSON 數據: {message.decode()}")
            continue
        if not isinstance(data, dict):
            print(f"接收到的數據不是字典: {data} (類型: {type(data)}) 來自 {client_address}")
            continue

        # 處理新客戶端加入
        if client_address not in clients:
            if "name" in data and data["name"].strip():  # 檢查名稱非空
                clients[client_address] = data["name"]

                # 分配陣營
                assigned_team = assign_team(positions)
                positions[client_address] = {"x": spawn_points[assigned_team][0], 
                                             "y": spawn_points[assigned_team][1], 
                                             "hp": 100, 
                                             "team": assigned_team}  # 初始化
                send_team_assignment(server_socket, client_address, assigned_team)
                print(f"{data['name']} 已從 {client_address} 加入")
            continue

        if data.get("action") == "attack":
            # 把攻擊的處理交給 handle_attack 函數
            handle_attack(data, server_socket, clients, positions)

        # 更新位置資料
        if "position" in data:
            # 更新玩家位置，同時保留血量
            if client_address in positions:
                positions[client_address].update(data["position"])
            else:
                positions[client_address] = data["position"]
    
        # 廣播位置更新給所有玩家
        broadcast_positions = {
            str(addr): {  # 確保地址是字串
                "x": pos["x"],
                "y": pos["y"],
                "name": clients.get(addr, "未知")
            }
            for addr, pos in positions.items()
        }
        # 廣播位置更新
        for other_client_address in clients.keys():
            filtered_positions = {
                str(addr): {  # 確保地址是字串
                    "x": pos["x"],
                    "y": pos["y"],
                    "name": clients.get(addr, "未知"),
                    "team": pos["team"],
                    "hp": pos["hp"]  # 加入血量資訊
                }
                for addr, pos in positions.items()
                #if addr != client_address  # 過濾掉自己
            }
            try:
                # 直接使用元組，不用 eval
                server_socket.sendto(
                    json.dumps({
                        "sender": clients[client_address],  # 發送者的名字
                        "message": data.get("message", ""),  # 傳送的訊息內容，若無訊息則默認為空字串
                        "positions": filtered_positions,   # 傳送過濾過的其他玩家位置資訊，包含位置和血量
                    }).encode(),
                    other_client_address  # 將資料發送到指定的客戶端地址
                )
            except Exception as e:
                print(f"發送位置數據給 {other_client_address} 時出錯: {e}")

if __name__ == "__main__":
    start_server()
