import pygame
import sys
import random
import json
import os
import hashlib
import time

# Initialize Pygame
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pizza Place Defense!")
clock = pygame.time.Clock()

# Player setup (pizza worker)
player = pygame.Rect(WIDTH//2 - 25, HEIGHT - 60, 50, 50)
player_speed = 7
lives = 3
score = 0

# Bullet setup (pizza slices)
bullets = []
bullet_speed = 10

# Enemy setup (criminals)
enemies = []
enemy_speed = 3
enemy_spawn_delay = 40
spawn_timer = 0

spawn_protect_time = 120  # 2 seconds at 60 FPS
spawn_protect_counter = spawn_protect_time

font = pygame.font.SysFont("Arial", 28)

# Ability state
show_ability_menu = False
ability_selected = False
active_abilities = set()
shield_timer = 0
# New ability state variables
piercing_enabled = False
triple_shot_enabled = False
rapid_fire_enabled = False
explosive_enabled = False
freeze_timer = 0
slowmo_timer = 0
rapid_fire_cooldown = 0

# Ability definitions
ALL_ABILITIES = [
    ("Faster Player", "player_speed"),
    ("Faster Bullets", "bullet_speed"),
    ("Slower Enemies", "enemy_speed"),
    ("Heal 1 HP", "heal"),
    ("Double Shot", "double_shot"),
    ("Shield (5s)", "shield"),
    ("Bigger Bullets", "big_bullet"),
    ("Triple Shot", "triple_shot"),
    ("Piercing Bullets", "piercing"),
    ("Rapid Fire", "rapid_fire"),
    ("Freeze Enemies (3s)", "freeze"),
    ("Extra Life", "extra_life"),
    ("Explosive Pizza", "explosive"),
    ("Slow Motion (3s)", "slowmo")
]

# Auto-save/load game state (now supports multiple saves)
SAVE_DIR = "saves"
os.makedirs(SAVE_DIR, exist_ok=True)
DEFAULT_SAVE = os.path.join(SAVE_DIR, "autosave.json")
current_save_file = DEFAULT_SAVE

def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# --- USERNAME & PASSWORD PROMPT ---
def get_username_and_password():
    input_box = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 - 30, 300, 60)
    color_inactive = pygame.Color('lightskyblue3')
    color_active = pygame.Color('dodgerblue2')
    color = color_inactive
    active = False
    username = ''
    password = ''
    confirm = ''
    stage = 'username'  # 'username', 'password', 'confirm', 'login', 'error'
    error_msg = ''
    prompt_font = pygame.font.SysFont("Arial", 36)
    small_font = pygame.font.SysFont("Arial", 24)
    done = False
    show_pw = False
    while not done:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if input_box.collidepoint(event.pos):
                    active = True
                else:
                    active = False
                color = color_active if active else color_inactive
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    show_pw = not show_pw
                if active:
                    if event.key == pygame.K_RETURN:
                        if stage == 'username' and username.strip():
                            user_dir = os.path.join(SAVE_DIR, username)
                            user_file = os.path.join(user_dir, 'user.json')
                            if os.path.exists(user_file):
                                stage = 'login'
                                password = ''
                            else:
                                stage = 'password'
                                password = ''
                        elif stage == 'password' and password:
                            stage = 'confirm'
                            confirm = ''
                        elif stage == 'confirm' and confirm:
                            if password == confirm:
                                done = True
                            else:
                                error_msg = 'Passwords do not match!'
                                stage = 'password'
                                password = ''
                                confirm = ''
                        elif stage == 'login' and password:
                            user_dir = os.path.join(SAVE_DIR, username)
                            user_file = os.path.join(user_dir, 'user.json')
                            if os.path.exists(user_file):
                                with open(user_file, 'r') as f:
                                    data = json.load(f)
                                if hash_password(password) == data.get('password_hash'):
                                    done = True
                                else:
                                    error_msg = 'Incorrect password!'
                                    password = ''
                            else:
                                error_msg = 'User not found!'
                                stage = 'username'
                                username = ''
                                password = ''
                    elif event.key == pygame.K_BACKSPACE:
                        if stage == 'username':
                            username = username[:-1]
                        elif stage in ('password', 'login'):
                            password = password[:-1]
                        elif stage == 'confirm':
                            confirm = confirm[:-1]
                    elif len(username) < 16 and stage == 'username' and event.unicode.isalnum():
                        username += event.unicode
                    elif len(password) < 24 and stage in ('password', 'login') and event.unicode.isprintable():
                        password += event.unicode
                    elif len(confirm) < 24 and stage == 'confirm' and event.unicode.isprintable():
                        confirm += event.unicode
        screen.fill((245, 222, 179))
        if stage == 'username':
            prompt = prompt_font.render("Enter your username:", True, (0, 100, 0))
            val = username
        elif stage == 'password':
            prompt = prompt_font.render("Create a password:", True, (0, 100, 0))
            val = password if show_pw else '*'*len(password)
        elif stage == 'confirm':
            prompt = prompt_font.render("Confirm password:", True, (0, 100, 0))
            val = confirm if show_pw else '*'*len(confirm)
        elif stage == 'login':
            prompt = prompt_font.render("Enter your password:", True, (0, 100, 0))
            val = password if show_pw else '*'*len(password)
        else:
            prompt = prompt_font.render("Error!", True, (200, 0, 0))
            val = ''
        screen.blit(prompt, (WIDTH//2 - prompt.get_width()//2, HEIGHT//2 - 90))
        pygame.draw.rect(screen, color, input_box, 3, border_radius=10)
        txt_surface = prompt_font.render(val, True, (0, 0, 0))
        screen.blit(txt_surface, (input_box.x+10, input_box.y+10))
        if error_msg:
            err = small_font.render(error_msg, True, (200, 0, 0))
            screen.blit(err, (WIDTH//2 - err.get_width()//2, HEIGHT//2 + 40))
        hint = small_font.render("Press TAB to show/hide password", True, (80, 80, 80))
        if stage in ('password', 'confirm', 'login'):
            screen.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT//2 + 70))
        pygame.display.flip()
        clock.tick(30)
    return username.strip(), password, stage

# --- Get username and set up user save dir ---
while True:
    username, password, stage = get_username_and_password()
    USER_SAVE_DIR = os.path.join(SAVE_DIR, username)
    os.makedirs(USER_SAVE_DIR, exist_ok=True)
    user_file = os.path.join(USER_SAVE_DIR, 'user.json')
    if stage == 'login':
        # Already checked password in prompt
        break
    elif stage == 'confirm':
        # New user: save password hash
        with open(user_file, 'w') as f:
            json.dump({'password_hash': hash_password(password)}, f)
        break

# Update save/load to use USER_SAVE_DIR

def save_game_state():
    state = {
        "score": score,
        "lives": lives,
        "player_speed": player_speed,
        "bullet_speed": bullet_speed,
        "enemy_speed": enemy_speed,
        "active_abilities": list(active_abilities)
    }
    with open(current_save_file, "w") as f:
        json.dump(state, f)

def load_game_state(path=None):
    if path is None:
        path = current_save_file
    if os.path.exists(path):
        with open(path, "r") as f:
            state = json.load(f)
            return state
    return None

def list_save_files():
    if not os.path.exists(USER_SAVE_DIR):
        return []
    return [f for f in os.listdir(USER_SAVE_DIR) if f.endswith(".json")]

# --- Pizza Coins and Purchased Skins ---
COINS_FILE = os.path.join(USER_SAVE_DIR, 'coins.json')
if os.path.exists(COINS_FILE):
    with open(COINS_FILE, 'r') as f:
        coin_data = json.load(f)
        pizza_coins = coin_data.get('coins', 0)
        purchased_skins = set(coin_data.get('purchased_skins', [0]))  # Always unlock default skin
        enemies_defeated = coin_data.get('enemies_defeated', 0)
else:
    pizza_coins = 0
    purchased_skins = set([0])
    enemies_defeated = 0

def save_coins_and_skins():
    with open(COINS_FILE, 'w') as f:
        json.dump({'coins': pizza_coins, 'purchased_skins': list(purchased_skins), 'enemies_defeated': enemies_defeated}, f)

# --- THEME SHOP SYSTEM ---
THEME_FILE = os.path.join(USER_SAVE_DIR, 'theme.json')
COINS_THEME_FILE = os.path.join(USER_SAVE_DIR, 'coins.json')
# Load purchased themes and selected theme
if os.path.exists(COINS_THEME_FILE):
    with open(COINS_THEME_FILE, 'r') as f:
        coin_data = json.load(f)
        purchased_themes = set(coin_data.get('purchased_themes', [0]))  # Always unlock default theme
        selected_theme = coin_data.get('selected_theme', 0)
else:
    purchased_themes = set([0])
    selected_theme = 0

def save_coins_and_themes():
    # Save coins, purchased themes, and selected theme
    with open(COINS_THEME_FILE, 'w') as f:
        json.dump({'coins': pizza_coins, 'purchased_skins': list(purchased_skins), 'enemies_defeated': enemies_defeated, 'purchased_themes': list(purchased_themes), 'selected_theme': selected_theme}, f)

# Player skin options
SKIN_OPTIONS = [
    {'name': 'Classic Red', 'jacket': (220, 0, 0), 'cap': (220, 0, 0), 'price': 0},
    {'name': 'Blue Delivery', 'jacket': (0, 80, 220), 'cap': (0, 80, 220), 'price': 5},
    {'name': 'Green Apron', 'jacket': (0, 180, 0), 'cap': (0, 180, 0), 'price': 5},
    {'name': 'Black Leather', 'jacket': (40, 40, 40), 'cap': (40, 40, 40), 'price': 10},
    {'name': 'Sunshine Yellow', 'jacket': (255, 215, 0), 'cap': (255, 215, 0), 'price': 10},
    {'name': 'Purple Night', 'jacket': (120, 0, 180), 'cap': (120, 0, 180), 'price': 10},
    {'name': 'Pink Bubblegum', 'jacket': (255, 105, 180), 'cap': (255, 105, 180), 'price': 10},
    {'name': 'Teal Breeze', 'jacket': (0, 180, 180), 'cap': (0, 180, 180), 'price': 10},
    {'name': 'Orange Zest', 'jacket': (255, 140, 0), 'cap': (255, 140, 0), 'price': 10},
    {'name': 'Brownie', 'jacket': (120, 72, 0), 'cap': (120, 72, 0), 'price': 10},
    {'name': 'White Chef', 'jacket': (255, 255, 255), 'cap': (200, 200, 200), 'price': 15},
    {'name': 'Rainbow', 'jacket': (255, 0, 0), 'cap': (255, 127, 0), 'rainbow': True, 'price': 25},
    {'name': 'Gold Legend', 'jacket': (255, 215, 0), 'cap': (255, 223, 80), 'price': 20},
    {'name': 'Shadow', 'jacket': (30, 30, 30), 'cap': (10, 10, 10), 'price': 15},
    {'name': 'Minty Fresh', 'jacket': (152, 255, 152), 'cap': (0, 255, 127), 'price': 10},
    {'name': 'Sky Blue', 'jacket': (135, 206, 235), 'cap': (70, 130, 180), 'price': 10},
    {'name': 'Lime Pop', 'jacket': (191, 255, 0), 'cap': (127, 255, 0), 'price': 10},
    {'name': 'Firestorm', 'jacket': (255, 69, 0), 'cap': (255, 0, 0), 'price': 15},
    {'name': 'Frostbite', 'jacket': (180, 240, 255), 'cap': (0, 191, 255), 'price': 15},
    {'name': 'Royalty', 'jacket': (75, 0, 130), 'cap': (138, 43, 226), 'price': 20},
    {'name': 'Hatsune Miku', 'jacket': (0, 255, 255), 'cap': (0, 200, 255), 'hair': (0, 255, 200), 'price': 1000}
]
# Try to load skin selection from user file
skin_file = os.path.join(USER_SAVE_DIR, 'skin.json')
selected_skin = 0  # Default skin index
if os.path.exists(skin_file):
    with open(skin_file, 'r') as f:
        selected_skin = json.load(f).get('skin', 0)

# --- THEME OPTIONS ---
THEME_OPTIONS = [
    {'name': 'Classic Pizza Parlor', 'floor': (245, 222, 179), 'tile1': (255, 255, 255), 'tile2': (220, 0, 0), 'counter': (200, 180, 120), 'price': 1000},
    {'name': 'Neon Night', 'floor': (20, 20, 40), 'tile1': (0, 255, 255), 'tile2': (255, 0, 255), 'counter': (40, 40, 80), 'price': 1200},
    {'name': 'Retro Diner', 'floor': (255, 240, 200), 'tile1': (255, 105, 180), 'tile2': (0, 191, 255), 'counter': (255, 105, 180), 'price': 1500},
    {'name': 'Golden Palace', 'floor': (255, 215, 0), 'tile1': (255, 255, 255), 'tile2': (255, 223, 80), 'counter': (255, 215, 0), 'price': 2000},
    {'name': 'Haunted Pizza', 'floor': (40, 40, 40), 'tile1': (120, 0, 180), 'tile2': (255, 255, 255), 'counter': (80, 0, 120), 'price': 1800},
    {'name': 'Winter Wonderland', 'floor': (220, 240, 255), 'tile1': (255, 255, 255), 'tile2': (0, 191, 255), 'counter': (180, 240, 255), 'price': 1600},
    {'name': 'Jungle Fever', 'floor': (180, 255, 180), 'tile1': (0, 180, 0), 'tile2': (191, 255, 0), 'counter': (0, 180, 0), 'price': 1400},
    {'name': 'Inferno', 'floor': (255, 69, 0), 'tile1': (255, 255, 255), 'tile2': (255, 140, 0), 'counter': (255, 69, 0), 'price': 1700},
    {'name': 'Royal Court', 'floor': (75, 0, 130), 'tile1': (255, 255, 255), 'tile2': (138, 43, 226), 'counter': (75, 0, 130), 'price': 1900}
]

BOT_COST = 100  # Cost to buy a bot cashier

# Define button rects before using them in main_menu_buttons
play_button_rect = pygame.Rect(WIDTH//2 - 100, 420, 200, 60)
saves_button_rect = pygame.Rect(WIDTH//2 - 100, 500, 200, 50)
skins_button_rect = pygame.Rect(WIDTH//2 - 100, 570, 200, 50)
save_account_button_rect = pygame.Rect(WIDTH//2 - 100, 640, 200, 50)
games_button_rect = pygame.Rect(WIDTH//2 - 100, 710, 200, 50)
options_button_rect = pygame.Rect(WIDTH//2 - 100, 780, 200, 50)
credits_button_rect = pygame.Rect(WIDTH//2 - 100, 850, 200, 50)
help_button_rect = pygame.Rect(WIDTH//2 - 100, 920, 200, 50)
exit_button_rect = pygame.Rect(WIDTH//2 - 100, 990, 200, 50)
# --- MAIN MENU SCROLLING ---
main_menu_buttons = [
    {'rect': play_button_rect, 'color': (255, 140, 0), 'border': (220, 100, 0), 'text': 'PLAY'},
    {'rect': saves_button_rect, 'color': (0, 180, 0), 'border': (0, 100, 0), 'text': 'SAVES'},
    {'rect': skins_button_rect, 'color': (80, 80, 220), 'border': (40, 40, 120), 'text': 'SKINS'},
    {'rect': save_account_button_rect, 'color': (200, 200, 0), 'border': (120, 120, 0), 'text': 'SAVE ACCOUNT'},
    {'rect': games_button_rect, 'color': (255, 80, 200), 'border': (180, 0, 120), 'text': 'GAMES'},
    {'rect': options_button_rect, 'color': (120, 120, 120), 'border': (80, 80, 80), 'text': 'OPTIONS'},
    {'rect': credits_button_rect, 'color': (255, 255, 255), 'border': (120, 120, 120), 'text': 'CREDITS'},
    {'rect': help_button_rect, 'color': (0, 200, 255), 'border': (0, 100, 180), 'text': 'HELP'},
    {'rect': exit_button_rect, 'color': (200, 0, 0), 'border': (120, 0, 0), 'text': 'EXIT'}
]
main_menu_scroll_offset = 0
main_menu_max_visible = 3
main_menu_button_height = 70

# --- Bot Cashier Shop System ---
BOT_FILE = os.path.join(USER_SAVE_DIR, 'bots.json')
if os.path.exists(BOT_FILE):
    with open(BOT_FILE, 'r') as f:
        bot_data = json.load(f)
        bot_positions = bot_data.get('positions', [])
else:
    bot_positions = []  # No bots at start

def save_bot_positions():
    with open(BOT_FILE, 'w') as f:
        json.dump({'positions': bot_positions}, f)

# Start menu loop with Play and Saves buttons
show_start_menu = True
selected_save = None  # Initialize selected_save before use
while show_start_menu:
    screen.fill((245, 222, 179))
    # Draw title and instructions
    title = font.render("🍕 Pizza Place Defense! 🍕", True, (220, 0, 0))
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 120))
    instr1 = font.render("Defend the pizza place from criminals!", True, (0, 100, 0))
    instr2 = font.render("Move: Arrow keys or WASD", True, (0, 0, 0))
    instr3 = font.render("Shoot: SPACE | Pick upgrades: 1/2/3", True, (0, 0, 0))
    instr4 = font.render("Press SPACE or click Play to Start", True, (255, 140, 0))
    screen.blit(instr1, (WIDTH//2 - instr1.get_width()//2, 200))
    screen.blit(instr2, (WIDTH//2 - instr2.get_width()//2, 250))
    screen.blit(instr3, (WIDTH//2 - instr3.get_width()//2, 290))
    screen.blit(instr4, (WIDTH//2 - instr4.get_width()//2, 370))
    # Draw main menu buttons with scrolling
    start = main_menu_scroll_offset
    end = min(len(main_menu_buttons), start + main_menu_max_visible)
    visible_buttons = main_menu_buttons[start:end]
    button_rects = []
    for i, btn in enumerate(visible_buttons):
        rect = pygame.Rect(WIDTH//2 - 100, 420 + i*main_menu_button_height, 200, 60)
        button_rects.append(rect)
        pygame.draw.rect(screen, btn['color'], rect, border_radius=20)
        pygame.draw.rect(screen, btn['border'], rect, 4, border_radius=20)
        btn_text = font.render(btn['text'], True, (255, 255, 255))
        screen.blit(btn_text, (rect.centerx - btn_text.get_width()//2, rect.centery - btn_text.get_height()//2))
    # Draw scroll arrows if needed
    if main_menu_scroll_offset > 0:
        up_arrow = font.render("▲", True, (0, 100, 0))
        screen.blit(up_arrow, (WIDTH//2 - up_arrow.get_width()//2, 400))
    if end < len(main_menu_buttons):
        down_arrow = font.render("▼", True, (0, 100, 0))
        screen.blit(down_arrow, (WIDTH//2 - down_arrow.get_width()//2, 420 + main_menu_max_visible*main_menu_button_height))
    pygame.display.flip()
    events = pygame.event.get()  # <-- Fix: store events for reuse
    for event in events:
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                show_start_menu = False
            elif event.key == pygame.K_w and main_menu_scroll_offset > 0:
                main_menu_scroll_offset -= 1
            elif event.key == pygame.K_s and end < len(main_menu_buttons):
                main_menu_scroll_offset += 1
        if event.type == pygame.MOUSEBUTTONDOWN:
            # Mouse wheel scroll support for main menu
            if event.button == 4 and main_menu_scroll_offset > 0:  # Mouse wheel up
                main_menu_scroll_offset -= 1
            if event.button == 5 and end < len(main_menu_buttons):  # Mouse wheel down
                main_menu_scroll_offset += 1
            if event.button == 1:
                for i, rect in enumerate(button_rects):
                    btn_idx = start + i
                    if rect.collidepoint(event.pos):
                        btn_text = main_menu_buttons[btn_idx]['text']
                        if btn_text == 'PLAY':
                            # Create a new save file for this session
                            timestamp = time.strftime("%Y%m%d_%H%M%S")
                            new_save_name = f"save_{timestamp}.json"
                            current_save_file = os.path.join(USER_SAVE_DIR, new_save_name)
                            # Initialize save with starting state
                            state = {
                                "score": 0,
                                "lives": 3,
                                "player_speed": 7,
                                "bullet_speed": 10,
                                "enemy_speed": 3,
                                "active_abilities": []
                            }
                            with open(current_save_file, "w") as f:
                                json.dump(state, f)
                            selected_save = current_save_file
                            show_start_menu = False
                        elif btn_text == 'SAVES':
                            # Show save selection menu
                            selecting_save = True
                            while selecting_save:
                                screen.fill((245, 222, 179))
                                sel_title = font.render("Select a Save", True, (0, 100, 0))
                                screen.blit(sel_title, (WIDTH//2 - sel_title.get_width()//2, 100))
                                save_files = list_save_files()
                                if not save_files:
                                    no_saves = font.render("No saves found.", True, (200, 0, 0))
                                    screen.blit(no_saves, (WIDTH//2 - no_saves.get_width()//2, 200))
                                save_rects = []
                                for i, fname in enumerate(save_files):
                                    rect = pygame.Rect(WIDTH//2 - 150, 180 + i*60, 300, 50)
                                    save_rects.append(rect)
                                    pygame.draw.rect(screen, (255, 255, 255), rect, border_radius=10)
                                    pygame.draw.rect(screen, (0, 100, 0), rect, 2, border_radius=10)
                                    txt = font.render(fname, True, (0, 100, 0))
                                    screen.blit(txt, (rect.centerx - txt.get_width()//2, rect.centery - rect.height//2))
                                pygame.display.flip()
                                for event2 in pygame.event.get():
                                    if event2.type == pygame.QUIT:
                                        pygame.quit()
                                        sys.exit()
                                    if event2.type == pygame.KEYDOWN and event2.key == pygame.K_ESCAPE:
                                        selecting_save = False
                                    if event2.type == pygame.MOUSEBUTTONDOWN and event2.button == 1:
                                        for i, rect in enumerate(save_rects):
                                            if rect.collidepoint(event2.pos):
                                                current_save_file = os.path.join(USER_SAVE_DIR, save_files[i])
                                                selected_save = current_save_file
                                                show_start_menu = False
                                                selecting_save = False
                        elif btn_text == 'SKINS':
                            # Show skin selection menu with scrolling and purchase logic
                            selecting_skin = True
                            scroll_offset = 0
                            max_visible = 6  # Number of skins visible at once
                            skin_height = 70
                            skin_message = ''
                            while selecting_skin:
                                screen.fill((245, 222, 179))
                                sel_title = font.render("Select a Skin", True, (0, 100, 0))
                                screen.blit(sel_title, (WIDTH//2 - sel_title.get_width()//2, 100))
                                coin_text = font.render(f"Pizza Coins: {pizza_coins}", True, (255, 215, 0))
                                screen.blit(coin_text, (WIDTH//2 - coin_text.get_width()//2, 140))
                                # Bot cashier purchase button
                                bot_rect = pygame.Rect(WIDTH//2 - 150, 180 + max_visible*skin_height, 300, 60)
                                pygame.draw.rect(screen, (0, 120, 255), bot_rect, border_radius=12)
                                pygame.draw.rect(screen, (0, 0, 0), bot_rect, 2, border_radius=12)
                                bot_txt = font.render(f"Buy Bot Cashier ({BOT_COST} coins)", True, (255,255,255))
                                screen.blit(bot_txt, (bot_rect.centerx - bot_txt.get_width()//2, bot_rect.centery - bot_txt.get_height()//2))
                                bot_count_txt = font.render(f"You have: {len(bot_positions)}", True, (0,255,255))
                                screen.blit(bot_count_txt, (bot_rect.centerx - bot_count_txt.get_width()//2, bot_rect.centery + 18))
                                # Skin selection
                                skin_rects = []
                                start = scroll_offset
                                end = min(len(SKIN_OPTIONS), start + max_visible)
                                for i, skin in enumerate(SKIN_OPTIONS[start:end]):
                                    idx = start + i
                                    rect = pygame.Rect(WIDTH//2 - 150, 180 + i*skin_height, 300, 60)
                                    skin_rects.append(rect)
                                    # Dim if not purchased
                                    if idx not in purchased_skins:
                                        color = tuple(c//2 for c in skin['jacket'])
                                    else:
                                        color = skin['jacket']
                                    pygame.draw.rect(screen, color, rect, border_radius=12)
                                    pygame.draw.rect(screen, (0, 0, 0), rect, 2, border_radius=12)
                                    txt = font.render(skin['name'], True, (255, 255, 255))
                                    screen.blit(txt, (rect.centerx - txt.get_width()//2, rect.centery - txt.get_height()//2))
                                    pygame.draw.ellipse(screen, skin['cap'], (rect.x+10, rect.y+10, 40, 18))
                                    # Price/lock icon
                                    if idx not in purchased_skins:
                                        price_text = font.render(f"{skin['price']} coins", True, (255, 215, 0))
                                        screen.blit(price_text, (rect.right - 90, rect.y+10))
                                        lock = font.render("🔒", True, (0,0,0))
                                        screen.blit(lock, (rect.x+5, rect.y+35))
                                    elif idx == selected_skin:
                                        check = font.render("✔", True, (0,200,0))
                                        screen.blit(check, (rect.right - 40, rect.y+10))
                                # Draw scroll indicators if needed
                                if scroll_offset > 0:
                                    up_arrow = font.render("▲", True, (0, 100, 0))
                                    screen.blit(up_arrow, (WIDTH//2 - up_arrow.get_width()//2, 150))
                                if end < len(SKIN_OPTIONS):
                                    down_arrow = font.render("▼", True, (0, 100, 0))
                                    screen.blit(down_arrow, (WIDTH//2 - down_arrow.get_width()//2, 180 + max_visible*skin_height))
                                # Show message if any
                                if skin_message:
                                    msg = font.render(skin_message, True, (200,0,0))
                                    screen.blit(msg, (WIDTH//2 - msg.get_width()//2, 180 + max_visible*skin_height + 40))
                                pygame.display.flip()
                                for event2 in pygame.event.get():
                                    if event2.type == pygame.QUIT:
                                        pygame.quit()
                                        sys.exit()
                                    if event2.type == pygame.KEYDOWN:
                                        if event2.key == pygame.K_ESCAPE:
                                            selecting_skin = False
                                            skin_message = ''
                                        elif event2.key == pygame.K_w and scroll_offset > 0:
                                            scroll_offset -= 1
                                        elif event2.key == pygame.K_s and end < len(SKIN_OPTIONS):
                                            scroll_offset += 1
                                    if event2.type == pygame.MOUSEBUTTONDOWN:
                                        if event2.button == 4 and scroll_offset > 0:  # Scroll up
                                            scroll_offset -= 1
                                        if event2.button == 5 and end < len(SKIN_OPTIONS):  # Scroll down
                                            scroll_offset += 1
                                        if event2.button == 1:
                                            # Check bot cashier purchase
                                            if bot_rect.collidepoint(event2.pos):
                                                if pizza_coins >= BOT_COST:
                                                    pizza_coins -= BOT_COST
                                                    skin_message = "Click behind the counter to place your new bot!"
                                                    placing_bot = True
                                                    while placing_bot:
                                                        screen.fill((245, 222, 179))
                                                        sel_title = font.render("Click to place your Bot Cashier behind the counter", True, (0, 100, 0))
                                                        screen.blit(sel_title, (WIDTH//2 - sel_title.get_width()//2, 100))
                                                        # Draw counter
                                                        pygame.draw.rect(screen, (200, 180, 120), (0, 0, WIDTH, 60))
                                                        pygame.draw.rect(screen, (160, 82, 45), (0, 55, WIDTH, 10))
                                                        # Draw existing bots
                                                        for bx, by in bot_positions:
                                                            pygame.draw.rect(screen, (0, 120, 255), (bx, by+10, 40, 40))
                                                        pygame.display.flip()
                                                        for event3 in pygame.event.get():
                                                            if event3.type == pygame.QUIT:
                                                                pygame.quit()
                                                                sys.exit()
                                                            if event3.type == pygame.MOUSEBUTTONDOWN and event3.button == 1:
                                                                mx, my = event3.pos
                                                                # Only allow placement behind counter (y between 60 and 120)
                                                                if 0 <= mx <= WIDTH and 60 <= my <= 120:
                                                                    bot_positions.append((mx-20, my-25))
                                                                    save_bot_positions()
                                                                    skin_message = f"Bot placed! You now have {len(bot_positions)} bots."
                                                                    placing_bot = False
                                                                    # Update bot_cashiers list
                                                                    bot_cashiers = [BotCashier(x, y) for (x, y) in bot_positions]
                                                                else:
                                                                    skin_message = "Place behind the counter (y=60-120)!"
                                            # Skin selection logic (move inside skin menu loop)
                                            for i, rect in enumerate(skin_rects):
                                                idx = start + i
                                                if rect.collidepoint(event2.pos):
                                                    if idx in purchased_skins:
                                                        selected_skin = idx
                                                        with open(skin_file, 'w') as f:
                                                            json.dump({'skin': selected_skin}, f)
                                                        skin_message = 'Equipped!'
                                                    else:
                                                        price = SKIN_OPTIONS[idx]['price']
                                                        if pizza_coins >= price:
                                                            pizza_coins -= price
                                                            purchased_skins.add(idx)
                                                            selected_skin = idx
                                                            save_coins_and_skins()
                                                            with open(skin_file, 'w') as f:
                                                                json.dump({'skin': selected_skin}, f)
                                                            skin_message = 'Purchased & Equipped!'
                                                        else:
                                                            skin_message = 'Not enough coins!'

    # Clamp scroll offset
    main_menu_scroll_offset = max(0, min(main_menu_scroll_offset, max(0, len(main_menu_buttons)-main_menu_max_visible)))
    clock.tick(30)

# Load selected save (if any)
if selected_save:
    loaded_state = load_game_state(selected_save)
else:
    loaded_state = load_game_state()
if loaded_state:
    score = loaded_state.get("score", 0)
    lives = loaded_state.get("lives", 3)
    player_speed = loaded_state.get("player_speed", 7)
    bullet_speed = loaded_state.get("bullet_speed", 10)
    enemy_speed = loaded_state.get("enemy_speed", 3)
    active_abilities = set(loaded_state.get("active_abilities", []))

# Projectile type: 'pizza' or 'bullet'
projectile_type = 'pizza'
projectile_types = ['pizza', 'bullet']
projectile_type_idx = 0

# Use selected theme for map colors in game loop
current_theme = THEME_OPTIONS[selected_theme]

# --- BOT CASHIERS ---
class BotCashier:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.rect = pygame.Rect(x, y, 40, 50)
        self.last_shot = 0
    def shoot(self, enemies, bot_bullets):
        now = pygame.time.get_ticks()
        if now - self.last_shot > 1000 and enemies:
            # Shoot at nearest enemy
            nearest = min(enemies, key=lambda e: abs(e.centerx-self.rect.centerx)+abs(e.centery-self.rect.centery))
            bullet_rect = pygame.Rect(self.rect.centerx-5, self.rect.bottom, 10, 20)
            bot_bullets.append({'rect': bullet_rect, 'target': nearest.center, 'speed': 12})
            self.last_shot = now

# --- Bot Cashier Shop System ---
BOT_FILE = os.path.join(USER_SAVE_DIR, 'bots.json')
if os.path.exists(BOT_FILE):
    with open(BOT_FILE, 'r') as f:
        bot_data = json.load(f)
        bot_positions = bot_data.get('positions', [])
else:
    bot_positions = []  # No bots at start

def save_bot_positions():
    with open(BOT_FILE, 'w') as f:
        json.dump({'positions': bot_positions}, f)

# Place cashiers at saved positions
bot_cashiers = [BotCashier(x, y) for (x, y) in bot_positions]
bot_bullets = []

# Main game loop
running = True
paused = False
pause_menu_rects = []
last_shot_time = 0
while running:
    # Handle pause menu
    if paused:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        pause_text = font.render("Game Paused", True, (255, 255, 0))
        screen.blit(pause_text, (WIDTH//2 - pause_text.get_width()//2, 160))
        resume_rect = pygame.Rect(WIDTH//2 - 120, 260, 240, 60)
        savequit_rect = pygame.Rect(WIDTH//2 - 120, 340, 240, 60)
        pygame.draw.rect(screen, (0, 180, 0), resume_rect, border_radius=15)
        pygame.draw.rect(screen, (0, 100, 0), resume_rect, 3, border_radius=15)
        resume_text = font.render("RESUME", True, (255, 255, 255))
        screen.blit(resume_text, (resume_rect.centerx - resume_text.get_width()//2, resume_rect.centery - resume_text.get_height()//2))
        pygame.draw.rect(screen, (220, 100, 0), savequit_rect, border_radius=15)
        pygame.draw.rect(screen, (180, 80, 0), savequit_rect, 3, border_radius=15)
        savequit_text = font.render("SAVE AND QUIT", True, (255, 255, 255))
        screen.blit(savequit_text, (savequit_rect.centerx - savequit_text.get_width()//2, savequit_rect.centery - savequit_text.get_height()//2))
        pygame.display.flip()
        paused_loop = True
        while paused_loop:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        paused = False
                        paused_loop = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if resume_rect.collidepoint(event.pos):
                        paused = False
                        paused_loop = False
                    if savequit_rect.collidepoint(event.pos):
                        save_game_state()
                        pygame.quit()
                        sys.exit()
        continue
    # Ability menu check
    if score >= 50 and not show_ability_menu:
        show_ability_menu = True
        ability_selected = False
        # Pick 3 random abilities
        ability_choices = random.sample(ALL_ABILITIES, 3)
    if show_ability_menu:
        # Draw overlay
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        menu_text = font.render("Choose an Ability! (1/2/3)", True, (255, 255, 0))
        screen.blit(menu_text, (WIDTH//2 - menu_text.get_width()//2, 120))
        for i, (name, _) in enumerate(ability_choices):
            opt = font.render(f"{i+1}: {name}", True, (0, 255, 0) if i==0 else (0, 200, 255) if i==1 else (255, 100, 0))
            screen.blit(opt, (WIDTH//2 - opt.get_width()//2, 180 + i*60))
        pygame.display.flip()
        # Wait for ability selection
        while not ability_selected:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    for i, (name, key) in enumerate(ability_choices):
                        if event.key == getattr(pygame, f'K_{i+1}'):
                            if key == "player_speed":
                                player_speed += 2
                            elif key == "bullet_speed":
                                bullet_speed += 5
                            elif key == "enemy_speed":
                                enemy_speed = max(1, enemy_speed - 1)
                            elif key == "heal":
                                lives += 1
                            elif key == "double_shot":
                                active_abilities.add("double_shot")
                            elif key == "shield":
                                shield_timer = 300  # 5 seconds at 60 FPS
                            elif key == "big_bullet":
                                active_abilities.add("big_bullet")
                            elif key == "triple_shot":
                                triple_shot_enabled = True
                            elif key == "piercing":
                                piercing_enabled = True
                            elif key == "rapid_fire":
                                rapid_fire_enabled = True
                            elif key == "freeze":
                                freeze_timer = 180  # 3 seconds at 60 FPS
                            elif key == "extra_life":
                                lives += 1
                            elif key == "explosive":
                                explosive_enabled = True
                            elif key == "slowmo":
                                slowmo_timer = 180  # 3 seconds at 60 FPS
                            save_game_state()
                            ability_selected = True
            clock.tick(30)
        score = 0
        show_ability_menu = False
        continue
    # Draw checkered floor
    screen.fill(current_theme['floor'])  # Pizza dough color
    tile_size = 40
    for y in range(300, HEIGHT, tile_size):
        for x in range(0, WIDTH, tile_size):
            if (x//tile_size + y//tile_size) % 2 == 0:
                pygame.draw.rect(screen, current_theme['tile1'], (x, y, tile_size, tile_size))
            else:
                pygame.draw.rect(screen, current_theme['tile2'], (x, y, tile_size, tile_size))
    # Draw pizza counter
    pygame.draw.rect(screen, current_theme['counter'], (0, 0, WIDTH, 60))
    pygame.draw.rect(screen, (160, 82, 45), (0, 55, WIDTH, 10))  # Counter edge
    # Draw tiled wall above counter
    for y in range(0, 60, 20):
        for x in range(0, WIDTH, 40):
            pygame.draw.rect(screen, (230, 230, 230), (x, y, 38, 18))
            pygame.draw.rect(screen, (200, 200, 200), (x, y, 38, 18), 2)
    # Draw pizza oven (left side)
    pygame.draw.ellipse(screen, (180, 80, 40), (30, 10, 80, 40))
    pygame.draw.rect(screen, (120, 60, 20), (60, 30, 40, 20))  # Oven opening
    pygame.draw.ellipse(screen, (255, 140, 0), (70, 35, 20, 10))  # Fire
    # Draw pizza on counter
    pygame.draw.circle(screen, (255, 223, 0), (WIDTH-80, 40), 22)  # Pizza base
    pygame.draw.circle(screen, (255, 180, 0), (WIDTH-80, 40), 22, 4)  # Crust
    for i in range(6):
        angle = i * 60
        x = WIDTH-80 + int(12 * pygame.math.Vector2(1, 0).rotate(angle).x)
        y = 40 + int(12 * pygame.math.Vector2(1, 0).rotate(angle).y)
        pygame.draw.circle(screen, (200, 0, 0), (x, y), 3)  # Pepperoni
    # Draw pizza sign/banner
    banner = font.render("\U0001F355 PIZZA PALACE \U0001F355", True, (220, 0, 0))
    screen.blit(banner, (WIDTH//2 - banner.get_width()//2, 10))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                paused = True
            if event.key == pygame.K_q:
                projectile_type_idx = (projectile_type_idx + 1) % len(projectile_types)
                projectile_type = projectile_types[projectile_type_idx]
    # Key states
    keys = pygame.key.get_pressed()
    if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and player.left > 0:
        player.x -= player_speed
    if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and player.right < WIDTH:
        player.x += player_speed
    if (keys[pygame.K_UP] or keys[pygame.K_w]) and player.top > 0:
        player.y -= player_speed
    if (keys[pygame.K_DOWN] or keys[pygame.K_s]) and player.bottom < HEIGHT:
        player.y += player_speed
    # Rapid fire logic
    can_shoot = True
    now = pygame.time.get_ticks()
    if rapid_fire_enabled:
        if now - last_shot_time < 120:
            can_shoot = False
    else:
        if now - last_shot_time < 250:
            can_shoot = False
    if keys[pygame.K_SPACE] and can_shoot:
        last_shot_time = now
        if triple_shot_enabled:
            for dx in [-20, 0, 20]:
                bullet_rect = pygame.Rect(player.centerx + dx, player.y, 10, 20)
                bullets.append({'rect': bullet_rect, 'type': projectile_type, 'piercing': piercing_enabled, 'explosive': explosive_enabled})
        elif "double_shot" in active_abilities:
            for dx in [-15, 5]:
                bullet_rect = pygame.Rect(player.centerx + dx, player.y, 10, 20)
                bullets.append({'rect': bullet_rect, 'type': projectile_type, 'piercing': piercing_enabled, 'explosive': explosive_enabled})
        else:
            bullet_rect = pygame.Rect(player.centerx - 5, player.y, 10, 20)
            bullets.append({'rect': bullet_rect, 'type': projectile_type, 'piercing': piercing_enabled, 'explosive': explosive_enabled})
    # Move bullets
    for bullet in bullets[:]:
        bullet['rect'].y -= bullet_speed if bullet['type'] == 'pizza' else bullet_speed + 5
        if bullet['rect'].bottom < 0:
            bullets.remove(bullet)
    # Freeze/slowmo timers
    if freeze_timer > 0:
        freeze_timer -= 1
    if slowmo_timer > 0:
        slowmo_timer -= 1
    # Spawn enemies
    spawn_timer += 1
    if spawn_timer >= enemy_spawn_delay:
        # Avoid spawning directly above the player
        while True:
            enemy_x = random.randint(0, WIDTH - 40)
            if not (player.x - 40 < enemy_x < player.x + player.width):
                break
        enemies.append(pygame.Rect(enemy_x, 0, 40, 40))  # Spawn at y=0
        spawn_timer = 0
    # Move enemies
    for enemy in enemies[:]:
        # Move enemy towards player
        if freeze_timer > 0:
            continue  # Enemies frozen
        move_amt = 1
        if slowmo_timer > 0:
            move_amt = 0.3
        if player.centerx < enemy.centerx:
            enemy.x -= move_amt
        elif player.centerx > enemy.centerx:
            enemy.x += move_amt
        if player.centery < enemy.centery:
            enemy.y -= move_amt
        elif player.centery > enemy.centery:
            enemy.y += move_amt
        # If enemy collides with player, lose a life (unless spawn protection or shield)
        if enemy.colliderect(player):
            if spawn_protect_counter <= 0:
                if shield_timer == 0:
                    enemies.remove(enemy)
                    lives -= 1
                    continue
                else:
                    enemies.remove(enemy)
                    continue
            else:
                enemies.remove(enemy)
                continue
        # If enemy is fully out of bounds, remove and lose a life (unless spawn protection)
        if (enemy.top > HEIGHT or enemy.bottom < 0 or enemy.right < 0 or enemy.left > WIDTH):
            enemies.remove(enemy)
            if spawn_protect_counter <= 0:
                lives -= 1
            continue
    # Bullet collision (fix: do not nest inside enemy loop)
    for bullet in bullets[:]:
        hit_any = False
        for enemy in enemies[:]:
            if enemy.colliderect(bullet['rect']):
                # Explosive effect
                if bullet.get('explosive', False):
                    for e2 in enemies[:]:
                        if e2.colliderect(pygame.Rect(bullet['rect'].x-30, bullet['rect'].y-30, 70, 70)):
                            if e2 in enemies:
                                enemies.remove(e2)
                                score += 1
                                enemies_defeated += 1
                    if bullet in bullets:
                        bullets.remove(bullet)
                    hit_any = True
                    break
                # Piercing effect
                if bullet.get('piercing', False):
                    if enemy in enemies:
                        enemies.remove(enemy)
                        score += 1
                        enemies_defeated += 1
                    hit_any = True
                    break
                # Normal bullet
                if enemy in enemies:
                    enemies.remove(enemy)
                    score += 1
                    enemies_defeated += 1
                if bullet in bullets:
                    bullets.remove(bullet)
                hit_any = True
                break
        # Remove bullet if it hit and is not piercing
        if hit_any and not bullet.get('piercing', False):
            if bullet in bullets:
                bullets.remove(bullet)

    # Award pizza coins for every 10 enemies defeated
    if enemies_defeated // 10 > (enemies_defeated-1) // 10:
        pizza_coins += 1
        save_coins_and_skins()

    # Draw player (heroic pizza delivery man)
    skin = SKIN_OPTIONS[selected_skin]
    if skin['name'] == 'Hatsune Miku':
        hair_color = skin.get('hair', (0,255,200))
        head_cx, head_cy = player.centerx, player.y+15
        left_hp = (head_cx-15, player.y+2)
        right_hp = (head_cx+15, player.y+2)
        # --- Hair: twin tails, smoother and shaded ---
        # Gradient/shading for hair
        for shade in range(0, 30, 10):
            c = (hair_color[0], min(255, hair_color[1]+shade), min(255, hair_color[2]+shade))
            # Left twin tail
            pygame.draw.arc(screen, c, (left_hp[0]-15, left_hp[1]-2+shade//4, 18, 70+shade//2), 2.7, 4.3, 8)
            # Right twin tail
            pygame.draw.arc(screen, c, (right_hp[0]-3, right_hp[1]-2+shade//4, 18, 70+shade//2), 5.5, 0.7, 8)
        # Left twin tail base (blend into headphone)
        pygame.draw.ellipse(screen, hair_color, (left_hp[0]-7, left_hp[1]-8, 14, 18))
        pygame.draw.ellipse(screen, hair_color, (left_hp[0]-18, left_hp[1]+58, 14, 24))
        pygame.draw.circle(screen, (255,0,0), (left_hp[0], left_hp[1]+38), 5)
        # Right twin tail base (blend into headphone)
        pygame.draw.ellipse(screen, hair_color, (right_hp[0]-7, right_hp[1]-8, 14, 18))
        pygame.draw.ellipse(screen, hair_color, (right_hp[0]+4, right_hp[1]+58, 14, 24))
        pygame.draw.circle(screen, (255,0,0), (right_hp[0], right_hp[1]+38), 5)
        # Connect twin tails to headphones (filled polygons for seamless blend)
        pygame.draw.polygon(screen, hair_color, [left_hp, (left_hp[0]-7, left_hp[1]+8), (left_hp[0], left_hp[1]+38)])
        pygame.draw.polygon(screen, hair_color, [right_hp, (right_hp[0]+7, right_hp[1]+8), (right_hp[0], right_hp[1]+38)])
        # Hair top (fringe/bangs, improved)
        pygame.draw.ellipse(screen, hair_color, (head_cx-15, player.y-14, 30, 22))
        pygame.draw.rect(screen, hair_color, (head_cx-15, player.y-2, 30, 12))
        # Fringe strands
        pygame.draw.polygon(screen, (0, 220, 180), [(head_cx-8, player.y-2), (head_cx-12, player.y+8), (head_cx-4, player.y+8)])
        pygame.draw.polygon(screen, (0, 220, 180), [(head_cx+8, player.y-2), (head_cx+12, player.y+8), (head_cx+4, player.y+8)])
        # --- Headphones ---
        pygame.draw.circle(screen, (40,40,40), (player.centerx-15, player.y+7), 8)
        pygame.draw.circle(screen, (40,40,40), (player.centerx+15, player.y+7), 8)
        pygame.draw.rect(screen, (40,40,40), (player.centerx-18, player.y+2, 36, 7))
        pygame.draw.rect(screen, (255,0,255), (player.centerx-18, player.y+2, 7, 7))
        pygame.draw.rect(screen, (255,0,255), (player.centerx+11, player.y+2, 7, 7))
        # --- Face ---
        pygame.draw.circle(screen, (255, 224, 189), (player.centerx, player.y+15), 13)
        # Eyes (large, blue-green)
        pygame.draw.ellipse(screen, (0, 200, 255), (player.centerx-8, player.y+10, 8, 7))
        pygame.draw.ellipse(screen, (0, 200, 255), (player.centerx+1, player.y+10, 8, 7))
        pygame.draw.circle(screen, (0, 0, 0), (player.centerx-5, player.y+13), 2)
        pygame.draw.circle(screen, (0, 0, 0), (player.centerx+5, player.y+13), 2)
        # Nose
        pygame.draw.ellipse(screen, (240, 180, 140), (player.centerx-2, player.y+16, 4, 3))
        # Smile
        pygame.draw.arc(screen, (180, 80, 40), (player.centerx-7, player.y+18, 14, 8), 3.14, 0, 3)
        # Cheek blush
        pygame.draw.circle(screen, (255, 180, 180), (player.centerx-7, player.y+18), 2)
        pygame.draw.circle(screen, (255, 180, 180), (player.centerx+7, player.y+18), 2)
        # --- Outfit ---
        # Dress (black/gray with teal trim)
        pygame.draw.rect(screen, (60,60,60), (player.x+10, player.y+20, 30, 30))
        pygame.draw.rect(screen, (0, 255, 255), (player.x+10, player.y+20, 30, 5)) # teal collar
        # Skirt (pleated, teal border)
        pygame.draw.rect(screen, (60, 180, 180), (player.x+10, player.y+50, 30, 10))
        pygame.draw.rect(screen, (0,255,255), (player.x+10, player.y+58, 30, 4))
        for i in range(5):
            pygame.draw.polygon(screen, (0, 200, 255), [(player.x+12+i*6, player.y+60), (player.x+16+i*6, player.y+60), (player.x+14+i*6, player.y+55)])
        # Teal tie
        pygame.draw.polygon(screen, (0, 200, 255), [(player.centerx, player.y+25), (player.centerx-3, player.y+38), (player.centerx+3, player.y+38)])
        # --- Sleeves (detached, black with teal trim) ---
        pygame.draw.rect(screen, (60,60,60), (player.x-10, player.y+38, 10, 12))
        pygame.draw.rect(screen, (0,255,255), (player.x-10, player.y+48, 10, 2))
        pygame.draw.rect(screen, (60,60,60), (player.x+52, player.y+38, 10, 12))
        pygame.draw.rect(screen, (0,255,255), (player.x+52, player.y+48, 10, 2))
        # --- Boots (black with teal soles) ---
        pygame.draw.rect(screen, (60,60,60), (player.x+10, player.y+60, 10, 7))
        pygame.draw.rect(screen, (0,255,255), (player.x+10, player.y+65, 10, 2))
        pygame.draw.rect(screen, (60,60,60), (player.x+30, player.y+60, 10, 7))
        pygame.draw.rect(screen, (0,255,255), (player.x+30, player.y+65, 10, 2))
        # --- Delivery bag ---
        pygame.draw.rect(screen, (0, 200, 255), (player.x-10, player.y+28, 16, 22))
        pygame.draw.circle(screen, (0, 255, 255), (player.x-2, player.y+38), 5)
        # Left hand: pizza box
        pygame.draw.rect(screen, (255, 255, 200), (player.x-18, player.y+44, 22, 8))
        pygame.draw.rect(screen, (255, 180, 0), (player.x-18, player.y+44, 22, 3))
        # Right hand: gun
        pygame.draw.rect(screen, (80, 80, 80), (player.x+52, player.y+38, 14, 6))
        pygame.draw.rect(screen, (40, 40, 40), (player.x+58, player.y+44, 6, 8))
        pygame.draw.circle(screen, (200, 200, 200), (player.x+62, player.y+41), 3)
        # Arms (skin)
        pygame.draw.rect(screen, (255, 224, 189), (player.x-10, player.y+38, 10, 8))
        pygame.draw.rect(screen, (255, 224, 189), (player.x+52, player.y+38, 10, 8))
    else:
        # Body (jacket with pizza logo)
        pygame.draw.rect(screen, skin['jacket'], (player.x+10, player.y+20, 30, 30))
        pygame.draw.circle(screen, (255, 223, 0), (player.x+25, player.y+35), 7)  # Pizza logo on chest
        pygame.draw.circle(screen, (200, 0, 0), (player.x+25, player.y+35), 3)  # Pepperoni on logo
        # Blue jeans
        pygame.draw.rect(screen, (40, 60, 180), (player.x+10, player.y+50, 30, 10))
        # White sneakers
        pygame.draw.rect(screen, (255, 255, 255), (player.x+10, player.y+60, 10, 7))
        pygame.draw.rect(screen, (255, 255, 255), (player.x+30, player.y+60, 10, 7))
        # Face (cartoon, expressive)
        pygame.draw.circle(screen, (255, 224, 189), (player.centerx, player.y+15), 13)
        # Eyes (white sclera, black pupils)
        pygame.draw.ellipse(screen, (255, 255, 255), (player.centerx-8, player.y+10, 7, 6))
        pygame.draw.ellipse(screen, (255, 255, 255), (player.centerx+1, player.y+10, 7, 6))
        pygame.draw.circle(screen, (0, 0, 0), (player.centerx-5, player.y+13), 2)
        pygame.draw.circle(screen, (0, 0, 0), (player.centerx+5, player.y+13), 2)
        # Nose
        pygame.draw.ellipse(screen, (240, 180, 140), (player.centerx-2, player.y+16, 4, 3))
        # Smile (thicker, more visible)
        pygame.draw.arc(screen, (180, 80, 40), (player.centerx-7, player.y+18, 14, 8), 3.14, 0, 3)
        # Cheek blush
        pygame.draw.circle(screen, (255, 180, 180), (player.centerx-7, player.y+18), 2)
        pygame.draw.circle(screen, (255, 180, 180), (player.centerx+7, player.y+18), 2)
        # Cap (pizza slice logo)
        pygame.draw.ellipse(screen, skin['cap'], (player.centerx-13, player.y-2, 26, 12))
        pygame.draw.rect(screen, skin['cap'], (player.centerx-13, player.y+3, 26, 7))
        pygame.draw.rect(screen, (100, 0, 0), (player.centerx-13, player.y+7, 26, 3))  # Cap brim
        pygame.draw.polygon(screen, (255, 223, 0), [(player.centerx, player.y+4), (player.centerx+4, player.y+10), (player.centerx-4, player.y+10)])  # Pizza slice logo
        pygame.draw.circle(screen, (200, 0, 0), (player.centerx, player.y+8), 1)  # Pepperoni on cap
        # Delivery bag (pizza logo)
        pygame.draw.rect(screen, (220, 0, 0), (player.x-10, player.y+28, 16, 22))
        pygame.draw.circle(screen, (255, 223, 0), (player.x-2, player.y+38), 5)
        pygame.draw.circle(screen, (200, 0, 0), (player.x-2, player.y+38), 2)
        # Left hand: pizza box
        pygame.draw.rect(screen, (255, 255, 200), (player.x-18, player.y+44, 22, 8))  # Box
        pygame.draw.rect(screen, (255, 180, 0), (player.x-18, player.y+44, 22, 3))  # Box lid
        # Right hand: gun
        pygame.draw.rect(screen, (80, 80, 80), (player.x+52, player.y+38, 14, 6))  # Gun body
        pygame.draw.rect(screen, (40, 40, 40), (player.x+58, player.y+44, 6, 8))  # Handle
        pygame.draw.circle(screen, (200, 200, 200), (player.x+62, player.y+41), 3)  # Muzzle
        # Arms
        pygame.draw.rect(screen, (255, 224, 189), (player.x-10, player.y+38, 10, 8))  # Left arm (pizza box)
        pygame.draw.rect(screen, (255, 224, 189), (player.x+52, player.y+38, 10, 8))  # Right arm (gun)

    # Draw bullets (pizza slices or gun bullets)
    for bullet in bullets:
        brect = bullet['rect']
        btype = bullet['type']
        if btype == 'pizza':
            if "big_bullet" in active_abilities:
                # Big pizza slice
                pygame.draw.polygon(screen, (255, 223, 0), [(brect.x-5, brect.y+30), (brect.x+15, brect.y+30), (brect.x+5, brect.y)])
                pygame.draw.arc(screen, (255, 180, 0), (brect.x-5, brect.y+25, 20, 10), 3.14, 0, 3)
                pygame.draw.circle(screen, (200, 0, 0), (brect.x+5, brect.y+15), 5)
                pygame.draw.circle(screen, (255, 255, 255), (brect.x+10, brect.y+20), 2)
            else:
                # Small pizza slice
                pygame.draw.polygon(screen, (255, 223, 0), [(brect.x, brect.y+20), (brect.x+10, brect.y+20), (brect.x+5, brect.y)])
                pygame.draw.arc(screen, (255, 180, 0), (brect.x, brect.y+15, 10, 6), 3.14, 0, 2)
                pygame.draw.circle(screen, (200, 0, 0), (brect.x+5, brect.y+10), 3)
                pygame.draw.circle(screen, (255, 255, 255), (brect.x+8, brect.y+15), 1)
        elif btype == 'bullet':
            # Gun bullet: small gray/black oval with yellow tip
            pygame.draw.ellipse(screen, (60, 60, 60), (brect.x, brect.y, 10, 20))
            pygame.draw.ellipse(screen, (255, 255, 0), (brect.x, brect.y, 10, 7))
            pygame.draw.rect(screen, (30, 30, 30), (brect.x, brect.y+7, 10, 13))

    # Draw enemies (cartoon robbers)
    for enemy in enemies:
        # Body
        pygame.draw.rect(screen, (30, 30, 30), enemy)
        # Striped shirt
        for i in range(3):
            pygame.draw.rect(screen, (255, 255, 255), (enemy.x, enemy.y+10+i*8, 40, 4))
        # Head
        pygame.draw.circle(screen, (255, 224, 189), (enemy.x+20, enemy.y+5), 12)
        # Mask
        pygame.draw.rect(screen, (255, 0, 0), (enemy.x+8, enemy.y, 24, 8))
        pygame.draw.circle(screen, (0, 0, 0), (enemy.x+14, enemy.y+4), 2)
        pygame.draw.circle(screen, (0, 0, 0), (enemy.x+26, enemy.y+4), 2)
        # Money bag
        pygame.draw.circle(screen, (200, 180, 60), (enemy.x+30, enemy.y+35), 7)
        pygame.draw.rect(screen, (120, 100, 20), (enemy.x+27, enemy.y+32, 6, 6))
        pygame.draw.line(screen, (0, 0, 0), (enemy.x+30, enemy.y+35), (enemy.x+33, enemy.y+30), 2)

    # Draw UI (hearts and pizza icons)
    for i in range(lives):
        # Heart icon
        pygame.draw.polygon(screen, (255, 0, 0), [(30+30*i, 20), (40+30*i, 10), (50+30*i, 20), (40+30*i, 35)])
        pygame.draw.circle(screen, (255, 0, 0), (35+30*i, 15), 7)
        pygame.draw.circle(screen, (255, 0, 0), (45+30*i, 15), 7)
    # Pizza icon for score
    pygame.draw.circle(screen, (255, 223, 0), (WIDTH-120, 30), 15)
    pygame.draw.circle(screen, (255, 180, 0), (WIDTH-120, 30), 15, 3)
    for i in range(4):
        angle = i * 90
        x = WIDTH-120 + int(8 * pygame.math.Vector2(1, 0).rotate(angle).x)
        y = 30 + int(8 * pygame.math.Vector2(1, 0).rotate(angle).y)
        pygame.draw.circle(screen, (200, 0, 0), (x, y), 2)
    score_text = font.render(f"{score}", True, (0, 100, 0))
    screen.blit(score_text, (WIDTH-100, 18))
    # Draw spawn protection indicator
    if spawn_protect_counter > 0:
        prot_text = font.render("Get Ready!", True, (0, 0, 200))
        screen.blit(prot_text, (WIDTH//2 - prot_text.get_width()//2, 40))
        spawn_protect_counter -= 1
    # Shield timer
    if shield_timer > 0:
        shield_timer -= 1
        shield_text = font.render("SHIELD!", True, (0, 255, 255))
        screen.blit(shield_text, (WIDTH//2 - shield_text.get_width()//2, 70))
    # Freeze/slowmo UI
    if freeze_timer > 0:
        freeze_text = font.render("FREEZE!", True, (0, 200, 255))
        screen.blit(freeze_text, (WIDTH//2 - freeze_text.get_width()//2, 100))
    if slowmo_timer > 0:
        slowmo_text = font.render("SLOW MOTION!", True, (200, 0, 255))
        screen.blit(slowmo_text, (WIDTH//2 - slowmo_text.get_width()//2, 130))
    # Game over
    if lives <= 0:
        over_text = font.render("Game Over! Press ESC to quit.", True, (200, 0, 0))
        screen.blit(over_text, (WIDTH//2 - over_text.get_width()//2, HEIGHT//2))
        pygame.display.flip()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            keys = pygame.key.get_pressed()
            if keys[pygame.K_ESCAPE]:
                pygame.quit()
                sys.exit()
            clock.tick(30)
    # Draw projectile type UI
    proj_text = font.render(f"Projectile: {'Pizza Slice' if projectile_type=='pizza' else 'Gun Bullet'} (Q to switch)", True, (0, 100, 0))
    screen.blit(proj_text, (WIDTH//2 - proj_text.get_width()//2, 70))

    # Bots shoot at enemies
    for bot in bot_cashiers:
        bot.shoot(enemies, bot_bullets)
    # Move bot bullets
    for bullet in bot_bullets[:]:
        bullet['rect'].y += bullet['speed']
        if bullet['rect'].top > HEIGHT:
            bot_bullets.remove(bullet)
    # Bot bullet collision
    for bullet in bot_bullets[:]:
        for enemy in enemies[:]:
            if enemy.colliderect(bullet['rect']):
                enemies.remove(enemy)
                if bullet in bot_bullets:
                    bot_bullets.remove(bullet)
                score += 1
                enemies_defeated += 1
                break
    # Draw bots
    for bot in bot_cashiers:
        # Cashier body
        pygame.draw.rect(screen, (255, 255, 255), (bot.x, bot.y+10, 40, 40))
        pygame.draw.circle(screen, (255, 224, 189), (bot.x+20, bot.y+10), 15)
        pygame.draw.rect(screen, (220, 0, 0), (bot.x+10, bot.y+35, 20, 10))  # Apron
        pygame.draw.rect(screen, (0, 0, 0), (bot.x+5, bot.y+45, 30, 5))  # Counter shadow
        # Eyes
        pygame.draw.circle(screen, (0,0,0), (bot.x+15, bot.y+10), 2)
        pygame.draw.circle(screen, (0,0,0), (bot.x+25, bot.y+10), 2)
        # Smile
        pygame.draw.arc(screen, (180, 80, 40), (bot.x+12, bot.y+15, 16, 8), 3.14, 0, 2)
        # Cap
        pygame.draw.ellipse(screen, (220,0,0), (bot.x+5, bot.y-2, 30, 12))
    # Draw bot bullets
    for bullet in bot_bullets:
        pygame.draw.ellipse(screen, (0, 120, 255), (bullet['rect'].x, bullet['rect'].y, 10, 20))
        pygame.draw.ellipse(screen, (255, 255, 255), (bullet['rect'].x, bullet['rect'].y, 10, 7))

    pygame.display.flip()
    clock.tick(60)
