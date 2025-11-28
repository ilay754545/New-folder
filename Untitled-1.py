# Dan's World: A Simple Pygame Adventure with Start Window
import pygame
import sys

class Location:
    def __init__(self, name, description):
        self.name = name
        self.description = description
        self.neighbors = {}

    def add_neighbor(self, direction, neighbor):
        self.neighbors[direction] = neighbor

    def get_details(self):
        details = f"You are at {self.name}. {self.description}"
        for direction, neighbor in self.neighbors.items():
            details += f" | To the {direction} is {neighbor.name}."
        return details

class Dan:
    def __init__(self, start_location):
        self.location = start_location

    def move(self, direction):
        if direction in self.location.neighbors:
            self.location = self.location.neighbors[direction]
            return f"Dan moves to the {direction}."
        else:
            return "You can't go that way."

# Create locations
home = Location("Home", "Dan's cozy house.")
forest = Location("Forest", "A mysterious forest with tall trees.")
lake = Location("Lake", "A peaceful lake shimmering in the sun.")

# Link locations
home.add_neighbor("north", forest)
forest.add_neighbor("south", home)
forest.add_neighbor("east", lake)
lake.add_neighbor("west", forest)

dan = Dan(home)

# Pygame setup
pygame.init()
WIDTH, HEIGHT = 900, 550  # Increased window width
font = pygame.font.SysFont("Arial", 24)

# Splash/start window
def start_window():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Welcome to Dan's World!")
    running = True
    while running:
        screen.fill((200, 220, 255))
        title = font.render("Welcome to Dan's World!", True, (0, 0, 100))
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
        btn_rect = pygame.Rect(WIDTH//2 - 60, 160, 120, 50)
        pygame.draw.rect(screen, (180, 180, 180), btn_rect)
        btn_text = font.render("Start Game", True, (0, 0, 0))
        screen.blit(btn_text, (WIDTH//2 - btn_text.get_width()//2, 175))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if btn_rect.collidepoint(event.pos):
                    running = False
        pygame.display.flip()
    return

def main_game():
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Dan's World")
    running = True
    message = "Welcome to Dan's World!"
    # Load map image
    try:
        map_img = pygame.image.load("map.png")
        map_img = pygame.transform.scale(map_img, (WIDTH, 260))  # Map area at top
        use_map_img = True
    except Exception:
        use_map_img = False
    def draw_button(text, x, y, w, h):
        rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(screen, (180, 180, 180), rect)
        label = font.render(text, True, (0, 0, 0))
        screen.blit(label, (x + 10, y + 10))
        return rect
    def draw_map():
        # Draw title above the map with extra space
        title = font.render("Dan's World Map", True, (0, 0, 100))
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 20))
        if use_map_img:
            screen.blit(map_img, (0, 60))
            loc_positions = {
                'Home': (180, 200),
                'Forest': (450, 120),
                'Lake': (750, 200)
            }
            dan_pos = loc_positions[dan.location.name]
            pygame.draw.circle(screen, (255, 200, 0), dan_pos, 12)
            dan_label = font.render("Dan", True, (0, 0, 0))
            screen.blit(dan_label, (dan_pos[0] - dan_label.get_width()//2, dan_pos[1] + 15))
        else:
            loc_positions = {
                'Home': (150, 160),
                'Forest': (450, 100),
                'Lake': (750, 160)
            }
            for name, pos in loc_positions.items():
                pygame.draw.circle(screen, (100, 100, 200), pos, 30)
                label = font.render(name, True, (255, 255, 255))
                screen.blit(label, (pos[0] - label.get_width()//2, pos[1] - 10))
            pygame.draw.line(screen, (50, 50, 50), loc_positions['Home'], loc_positions['Forest'], 4)
            pygame.draw.line(screen, (50, 50, 50), loc_positions['Forest'], loc_positions['Lake'], 4)
            dan_pos = loc_positions[dan.location.name]
            pygame.draw.circle(screen, (255, 200, 0), dan_pos, 12)
            dan_label = font.render("Dan", True, (0, 0, 0))
            screen.blit(dan_label, (dan_pos[0] - dan_label.get_width()//2, dan_pos[1] + 15))
    while running:
        screen.fill((240, 240, 255))
        draw_map()
        # Draw details/subtitles well below the map
        details = dan.location.get_details()
        text = font.render(details, True, (0, 150, 0))  # Green subtitles
        screen.blit(text, (20, 340))
        msg_text = font.render(message, True, (0, 150, 0))  # Green message
        screen.blit(msg_text, (20, 380))
        # Draw buttons at the bottom
        btns = {}
        btns['north'] = draw_button('North', 200, 450, 100, 40)
        btns['south'] = draw_button('South', 350, 450, 100, 40)
        btns['east'] = draw_button('East', 500, 450, 100, 40)
        btns['west'] = draw_button('West', 650, 450, 100, 40)
        btns['quit'] = draw_button('Quit', 800, 450, 80, 40)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                for dir, rect in btns.items():
                    if rect.collidepoint(pos):
                        if dir == 'quit':
                            running = False
                        else:
                            message = dan.move(dir)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    message = dan.move('north')
                elif event.key == pygame.K_DOWN:
                    message = dan.move('south')
                elif event.key == pygame.K_LEFT:
                    message = dan.move('west')
                elif event.key == pygame.K_RIGHT:
                    message = dan.move('east')
                elif event.key == pygame.K_q:
                    running = False
        pygame.display.flip()
    pygame.quit()
    sys.exit()

# Run splash then game
start_window()
main_game()
