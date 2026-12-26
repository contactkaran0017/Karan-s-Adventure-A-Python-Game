import math
import random
import sys
import pygame

# Controls: WASD / arrows to move, SPACE to attack, E to interact, ESC to pause.

pygame.init()
WIDTH, HEIGHT = 960, 640
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Karan's Adventure")
clock = pygame.time.Clock()
FPS = 60

FONT = pygame.font.SysFont("georgia", 22)
SMALL = pygame.font.SysFont("georgia", 16)
BIG = pygame.font.SysFont("georgia", 48, bold=True)

DARK = (14, 18, 29)
PANEL = (23, 30, 46)
GOLD = (242, 197, 92)
WHITE = (238, 239, 230)
GREEN = (78, 181, 112)
RED = (220, 77, 77)
BLUE = (90, 160, 220)
PURPLE = (151, 104, 210)

def draw_text(surface, text, font, color, pos, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    surface.blit(img, rect)

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

class Particle:
    def __init__(self, x, y, color):
        self.x, self.y = x, y
        angle = random.random() * math.tau
        speed = random.uniform(40, 150)
        self.vx, self.vy = math.cos(angle)*speed, math.sin(angle)*speed
        self.life = random.uniform(.25, .55)
        self.max_life = self.life
        self.color = color
    def update(self, dt):
        self.x += self.vx*dt
        self.y += self.vy*dt
        self.vx *= .94
        self.vy *= .94
        self.life -= dt
    def draw(self, surf):
        if self.life > 0:
            r = max(1, int(4*self.life/self.max_life))
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r)

class Enemy:
    def __init__(self, x, y, kind="slime"):
        self.x, self.y = float(x), float(y)
        self.kind = kind
        self.hp = 2 if kind == "slime" else 4
        self.max_hp = self.hp
        self.speed = 65 if kind == "slime" else 48
        self.damage = 8 if kind == "slime" else 13
        self.radius = 15 if kind == "slime" else 20
        self.hit_flash = 0
        self.attack_cooldown = random.random()
        self.alive = True

    def update(self, dt, player):
        if not self.alive:
            return
        dx, dy = player.x-self.x, player.y-self.y
        d = math.hypot(dx, dy)
        if d > 1 and d < 330:
            self.x += dx/d*self.speed*dt
            self.y += dy/d*self.speed*dt
        self.attack_cooldown -= dt
        self.hit_flash = max(0, self.hit_flash-dt)
        if d < self.radius+player.radius+4 and self.attack_cooldown <= 0:
            player.take_damage(self.damage)
            self.attack_cooldown = 1.0
        self.x = clamp(self.x, 35, WIDTH-35)
        self.y = clamp(self.y, 95, HEIGHT-35)

    def draw(self, surf):
        if not self.alive:
            return
        color = (255, 235, 220) if self.hit_flash else ((103, 190, 118) if self.kind=="slime" else (133, 91, 166))
        x, y = int(self.x), int(self.y)
        pygame.draw.ellipse(surf, (7, 10, 16), (x-self.radius, y+self.radius-3, self.radius*2, 9))
        pygame.draw.circle(surf, color, (x, y), self.radius)
        pygame.draw.circle(surf, (38, 45, 48), (x-5, y-3), 3)
        pygame.draw.circle(surf, (38, 45, 48), (x+5, y-3), 3)
        if self.hp < self.max_hp:
            pygame.draw.rect(surf, (45, 30, 35), (x-18, y-self.radius-10, 36, 5), border_radius=3)
            pygame.draw.rect(surf, RED, (x-18, y-self.radius-10, int(36*self.hp/self.max_hp), 5), border_radius=3)

class Player:
    def __init__(self):
        self.x, self.y = 120.0, 320.0
        self.radius = 16
        self.hp = 100
        self.max_hp = 100
        self.gold = 0
        self.xp = 0
        self.level = 1
        self.potions = 2
        self.facing = (1, 0)
        self.attack_timer = 0
        self.attack_cooldown = 0
        self.invuln = 0

    def take_damage(self, amount):
        if self.invuln <= 0:
            self.hp = max(0, self.hp-amount)
            self.invuln = .65

    def update(self, dt, keys):
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        if dx or dy:
            length = math.hypot(dx, dy)
            dx, dy = dx/length, dy/length
            self.facing = (dx, dy)
            self.x += dx*230*dt
            self.y += dy*230*dt
        self.x = clamp(self.x, 35, WIDTH-35)
        self.y = clamp(self.y, 105, HEIGHT-35)
        self.attack_timer = max(0, self.attack_timer-dt)
        self.attack_cooldown = max(0, self.attack_cooldown-dt)
        self.invuln = max(0, self.invuln-dt)

    def attack(self, enemies, particles):
        if self.attack_cooldown > 0:
            return
        self.attack_timer = .18
        self.attack_cooldown = .38
        fx, fy = self.facing
        hit_x, hit_y = self.x+fx*38, self.y+fy*38
        for enemy in enemies:
            if enemy.alive and distance((hit_x, hit_y), (enemy.x, enemy.y)) < enemy.radius+27:
                enemy.hp -= 1
                enemy.hit_flash = .12
                for _ in range(7):
                    particles.append(Particle(enemy.x, enemy.y, GOLD))
                if enemy.hp <= 0:
                    enemy.alive = False
                    self.gold += random.randint(3, 8)
                    self.xp += 1
                    if self.xp >= self.level*4:
                        self.xp = 0
                        self.level += 1
                        self.max_hp += 10
                        self.hp = min(self.max_hp, self.hp+25)

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        if self.invuln > 0 and int(self.invuln*18)%2 == 0:
            return
        pygame.draw.ellipse(surf, (7, 10, 16), (x-17, y+12, 34, 10))
        pygame.draw.circle(surf, (56, 89, 142), (x, y+3), 15)
        pygame.draw.circle(surf, (226, 190, 143), (x, y-8), 11)
        pygame.draw.arc(surf, (54, 36, 31), (x-11, y-20, 22, 20), math.pi, math.tau, 5)
        pygame.draw.circle(surf, (25, 28, 35), (x+4, y-9), 2)
        fx, fy = self.facing
        pygame.draw.line(surf, (205, 215, 226), (x+fx*10, y+fy*10), (x+fx*34, y+fy*34), 4)
        if self.attack_timer > 0:
            end = (x+fx*57, y+fy*57)
            pygame.draw.line(surf, (255, 232, 155), (x+fx*15, y+fy*15), end, 8)

def make_level(level):
    enemies = []
    count = 3 + level*2
    for _ in range(count):
        x = random.randint(260, WIDTH-70)
        y = random.randint(130, HEIGHT-70)
        kind = "wraith" if level >= 2 and random.random() < .35 else "slime"
        e = Enemy(x, y, kind)
        if level >= 3:
            e.hp += 1
            e.max_hp = e.hp
        enemies.append(e)
    return enemies

def draw_world(surf, level):
    surf.fill((27, 48, 43))
    # subtle grass tiles
    for y in range(75, HEIGHT, 48):
        for x in range(0, WIDTH, 48):
            shade = ((x//48+y//48)%2)
            pygame.draw.rect(surf, (29+shade*3, 53+shade*3, 45+shade*2), (x, y, 48, 48))
            if (x*7+y*3)%11 == 0:
                pygame.draw.circle(surf, (48, 75, 55), (x+12, y+17), 2)
    # ancient stones around edges
    for x in range(20, WIDTH, 120):
        pygame.draw.circle(surf, (67, 75, 70), (x, 90), 12, 3)
        pygame.draw.circle(surf, (67, 75, 70), (x, HEIGHT-17), 12, 3)
    # trees
    for tx, ty in [(250,150),(700,145),(820,400),(190,500),(520,530),(420,130)]:
        pygame.draw.ellipse(surf, (15, 28, 25), (tx-24,ty+17,48,16))
        pygame.draw.rect(surf, (91, 62, 42), (tx-5,ty,10,28))
        pygame.draw.circle(surf, (25, 88, 57), (tx,ty-8), 25)
        pygame.draw.circle(surf, (34, 107, 66), (tx-10,ty-15), 15)
    # glowing level portal
    px, py = WIDTH-90, HEIGHT//2
    pygame.draw.circle(surf, (73, 44, 112), (px,py), 31, 3)
    pygame.draw.circle(surf, (139, 94, 206), (px,py), 22, 2)
    pygame.draw.circle(surf, (85, 55, 140), (px,py), 12)

def draw_hud(surf, player, level, enemies_left, message, message_timer):
    pygame.draw.rect(surf, (13, 17, 28), (0,0,WIDTH,75))
    draw_text(surf, "KARAN'S ADVENTURE", pygame.font.SysFont("georgia", 25, bold=True), GOLD, (22, 13))
    draw_text(surf, f"Level {level}", SMALL, WHITE, (24, 46))
    # health bar
    pygame.draw.rect(surf, (58, 38, 45), (230, 20, 190, 18), border_radius=7)
    pygame.draw.rect(surf, RED, (230, 20, int(190*player.hp/player.max_hp), 18), border_radius=7)
    draw_text(surf, f"HP {player.hp}/{player.max_hp}", SMALL, WHITE, (435, 20))
    draw_text(surf, f"Gold: {player.gold}", SMALL, GOLD, (580, 20))
    draw_text(surf, f"Potions: {player.potions} [E]", SMALL, BLUE, (700, 20))
    draw_text(surf, f"Enemies: {enemies_left}", SMALL, WHITE, (835, 20))
    draw_text(surf, "WASD/Arrows Move  |  SPACE Attack  |  E Potion  |  ESC Pause", SMALL, (183,190,190), (230, 48))
    if message_timer > 0:
        draw_text(surf, message, FONT, GOLD, (WIDTH//2, 93), center=True)

def main():
    player = Player()
    level = 1
    enemies = make_level(level)
    particles = []
    state = "playing"
    message = "Find the glowing portal. Defeat the monsters!"
    message_timer = 3.5
    running = True

    while running:
        dt = min(clock.tick(FPS)/1000, .04)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    state = "paused" if state == "playing" else "playing"
                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        player.attack(enemies, particles)
                    elif event.key == pygame.K_e and player.potions > 0 and player.hp < player.max_hp:
                        player.potions -= 1
                        player.hp = min(player.max_hp, player.hp+35)
                        message, message_timer = "A warm light restores your health.", 2
                elif state in ("won", "lost") and event.key == pygame.K_RETURN:
                    if state == "won":
                        level += 1
                        player.hp = min(player.max_hp, player.hp+30)
                        player.potions += 1
                        player.x, player.y = 120, 320
                        enemies = make_level(level)
                        state = "playing"
                        message, message_timer = f"Chapter {level}: the shadows grow stronger!", 3
                    else:
                        player = Player()
                        level = 1
                        enemies = make_level(level)
                        particles.clear()
                        state = "playing"
                        message, message_timer = "A new adventure begins...", 2

        keys = pygame.key.get_pressed()
        if state == "playing":
            player.update(dt, keys)
            for enemy in enemies:
                enemy.update(dt, player)
            if player.hp <= 0:
                state = "lost"
            alive = [e for e in enemies if e.alive]
            # Portal is active after all enemies are defeated.
            if not alive and distance((player.x, player.y), (WIDTH-90, HEIGHT//2)) < 45:
                state = "won"
            message_timer = max(0, message_timer-dt)

        for p in particles[:]:
            p.update(dt)
            if p.life <= 0:
                particles.remove(p)

        draw_world(screen, level)
        # draw portal brighter when cleared
        if not any(e.alive for e in enemies):
            pygame.draw.circle(screen, (255, 220, 120), (WIDTH-90, HEIGHT//2), 34, 3)
        for enemy in enemies:
            enemy.draw(screen)
        player.draw(screen)
        for p in particles:
            p.draw(screen)
        draw_hud(screen, player, level, sum(e.alive for e in enemies), message, message_timer)

        if state != "playing":
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((5, 7, 15, 190))
            screen.blit(overlay, (0,0))
            if state == "paused":
                title, subtitle = "PAUSED", "Press ESC to continue"
            elif state == "won":
                title, subtitle = "CHAPTER CLEARED!", "Press ENTER to enter the next chapter"
            else:
                title, subtitle = "YOU HAVE FALLEN", "Press ENTER to try again"
            draw_text(screen, title, BIG, GOLD, (WIDTH//2, HEIGHT//2-35), center=True)
            draw_text(screen, subtitle, FONT, WHITE, (WIDTH//2, HEIGHT//2+25), center=True)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
