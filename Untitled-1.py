# Dan's World: A Simple Pygame Adventure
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
WIDTH, HEIGHT = 600, 300
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dan's World")
font = pygame.font.SysFont("Arial", 20)

# Button setup
def draw_button(text, x, y, w, h):
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(screen, (180, 180, 180), rect)
    label = font.render(text, True, (0, 0, 0))
    screen.blit(label, (x + 10, y + 10))
    return rect

running = True
message = "Welcome to Dan's World!"

while running:
    screen.fill((240, 240, 255))
    details = dan.location.get_details()
    text = font.render(details, True, (0, 0, 0))
    screen.blit(text, (20, 40))
    msg_text = font.render(message, True, (0, 100, 0))
    screen.blit(msg_text, (20, 10))

    # Draw buttons
    btns = {}
    btns['north'] = draw_button('North', 100, 200, 80, 40)
    btns['south'] = draw_button('South', 200, 200, 80, 40)
    btns['east'] = draw_button('East', 300, 200, 80, 40)
    btns['west'] = draw_button('West', 400, 200, 80, 40)
    btns['quit'] = draw_button('Quit', 500, 200, 80, 40)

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
