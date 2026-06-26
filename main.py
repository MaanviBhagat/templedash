# -*- coding: utf-8 -*-
"""
TEMPLE DASH - A Temple Run-Style Game
Built for Grade 6-8 Python & AI learners!

HOW TO PLAY:
  Left/Right Arrow Keys : Switch lanes
  Spacebar              : Jump over obstacles
  P                     : Pause / Unpause
  R                     : Restart (on Game Over screen)
  ESC                   : Quit

REQUIREMENTS:
  pip install pygame
"""

import pygame
import random
import sys
import math
import asyncio

pygame.init()
pygame.mixer.init()

SCREEN_W, SCREEN_H = 480, 720
FPS = 60

SKY_TOP    = (30,  10,  60)
SKY_BOT    = (80,  30, 120)
GROUND_COL = (40,  25,  15)
LANE_COL   = (60,  40,  20)
ROAD_EDGE  = (200, 170, 100)
SHOE_COL   = (30, 120, 200)
SKIN_COL   = (255, 200, 150)
SHIRT_COL  = (50, 200, 255)
PANTS_COL  = (30,  80, 180)
OBS_COL    = (200,  60,  40)
OBS_COL2   = (160,  30,  10)
COIN_COL   = (255, 220,  30)
COIN_SHINE = (255, 255, 180)
STAR_COL   = (255, 255, 220)
WHITE      = (255, 255, 255)
BLACK      = (0,   0,   0)
RED        = (220,  50,  50)
GREEN      = (50,  220,  80)
GOLD       = (255, 200,  30)
GREY       = (150, 150, 150)

LANE_XS    = [120, 240, 360]
LANE_COUNT = 3

ROAD_LEFT  = 80
ROAD_RIGHT = 400
GROUND_Y   = 560
ROAD_TOP   = 200

PLAYER_W   = 36
PLAYER_H   = 60
JUMP_VY    = -18
GRAVITY    = 0.7

BASE_SPEED      = 5
SPEED_INCREMENT = 0.8
SPEED_INTERVAL  = 15

OBS_MIN_GAP = 80
OBS_MAX_GAP = 160
COIN_CHANCE = 0.4
MAX_LIVES   = 3

def _silent():
    import array
    buf = array.array('h', [0] * 2205)
    return pygame.mixer.Sound(buffer=buf)

try:
    SND_COIN     = _silent()
    SND_JUMP     = _silent()
    SND_GAMEOVER = _silent()
except Exception:
    SND_COIN = SND_JUMP = SND_GAMEOVER = None

def play(snd):
    if snd:
        snd.play()

def lane_x_at_y(lane_idx, y):
    t = (y - ROAD_TOP) / (GROUND_Y - ROAD_TOP)
    t = max(0.0, min(1.0, t))
    horizon_cx = SCREEN_W // 2
    ground_cx  = LANE_XS[lane_idx]
    return horizon_cx + (ground_cx - horizon_cx) * t

def lane_width_at_y(y):
    t = (y - ROAD_TOP) / (GROUND_Y - ROAD_TOP)
    return max(0.3, min(1.0, t))

stars = [(random.randint(0, SCREEN_W), random.randint(0, ROAD_TOP + 40),
          random.uniform(0.5, 2.0)) for _ in range(60)]

def draw_background(surf):
    for y in range(ROAD_TOP):
        ratio = y / ROAD_TOP
        r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * ratio)
        g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * ratio)
        b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * ratio)
        pygame.draw.line(surf, (r, g, b), (0, y), (SCREEN_W, y))

    for sx, sy, sz in stars:
        pygame.draw.circle(surf, STAR_COL, (sx, sy), int(sz))

    road_pts = [
        (SCREEN_W // 2 - 20, ROAD_TOP),
        (SCREEN_W // 2 + 20, ROAD_TOP),
        (ROAD_RIGHT, SCREEN_H),
        (ROAD_LEFT,  SCREEN_H),
    ]
    pygame.draw.polygon(surf, LANE_COL, road_pts)
    pygame.draw.polygon(surf, ROAD_EDGE, road_pts, 3)
    pygame.draw.line(surf, (90, 65, 35),
                     (SCREEN_W // 2, ROAD_TOP), (LANE_XS[0] + 60, SCREEN_H), 2)
    pygame.draw.line(surf, (90, 65, 35),
                     (SCREEN_W // 2, ROAD_TOP), (LANE_XS[2] - 60, SCREEN_H), 2)
    pygame.draw.rect(surf, GROUND_COL, (0, SCREEN_H - 160, SCREEN_W, 160))


def draw_player(surf, px, py, jumping, frame):
    bw = PLAYER_W
    bh = PLAYER_H
    foot_bob = int(4 * math.sin(frame * 0.25)) if not jumping else 0
    pygame.draw.ellipse(surf, (20, 10, 5), (px - bw // 2, py - 4, bw, 8))
    leg_angle = math.sin(frame * 0.3) * 12 if not jumping else 0
    leg_top = (px, py - bh // 3)
    lfoot = (px - 10 + int(leg_angle), py + foot_bob)
    rfoot = (px + 10 - int(leg_angle), py - foot_bob)
    pygame.draw.line(surf, PANTS_COL, leg_top, lfoot, 5)
    pygame.draw.line(surf, PANTS_COL, leg_top, rfoot, 5)
    pygame.draw.ellipse(surf, SHOE_COL, (lfoot[0]-7, lfoot[1]-4, 14, 8))
    pygame.draw.ellipse(surf, SHOE_COL, (rfoot[0]-7, rfoot[1]-4, 14, 8))
    body_rect = pygame.Rect(px - bw // 4, py - bh * 3 // 4, bw // 2, bh // 2)
    pygame.draw.rect(surf, SHIRT_COL, body_rect, border_radius=4)
    arm_angle = -leg_angle
    larm = (px - 16 + int(arm_angle // 2), py - bh // 2 + int(arm_angle // 3))
    rarm = (px + 16 - int(arm_angle // 2), py - bh // 2 - int(arm_angle // 3))
    shoulder = (px, py - bh * 5 // 8)
    pygame.draw.line(surf, SKIN_COL, shoulder, larm, 4)
    pygame.draw.line(surf, SKIN_COL, shoulder, rarm, 4)
    head_cy = py - bh + 12
    pygame.draw.circle(surf, SKIN_COL, (px, head_cy), 13)
    pygame.draw.arc(surf, (80, 40, 0), (px - 13, head_cy - 14, 26, 20), 0, math.pi, 5)
    pygame.draw.circle(surf, BLACK, (px + 5, head_cy - 1), 3)
    pygame.draw.circle(surf, WHITE, (px + 6, head_cy - 2), 1)


def draw_obstacle(surf, ox, oy, ow, oh):
    rect = pygame.Rect(ox - ow // 2, oy - oh, ow, oh)
    pygame.draw.rect(surf, OBS_COL, rect, border_radius=4)
    pygame.draw.rect(surf, OBS_COL2, rect, 3, border_radius=4)
    for i in range(1, 3):
        y = rect.top + i * oh // 3
        pygame.draw.line(surf, OBS_COL2, (rect.left + 4, y), (rect.right - 4, y), 1)
    cx, cy = ox, oy - oh // 2
    pygame.draw.circle(surf, OBS_COL2, (cx, cy), oh // 5, 2)
    pygame.draw.line(surf, OBS_COL2, (cx, cy - oh//5), (cx, cy + oh//5), 2)


def draw_coin(surf, cx, cy, r, frame):
    spin = abs(math.cos(frame * 0.12))
    w = max(4, int(r * 2 * spin))
    coin_rect = pygame.Rect(cx - w // 2, cy - r, w, r * 2)
    pygame.draw.ellipse(surf, COIN_COL, coin_rect)
    if w > 6:
        pygame.draw.ellipse(surf, COIN_SHINE, (cx - w // 4, cy - r + 3, w // 3, r // 2))
    pygame.draw.ellipse(surf, (200, 160, 0), coin_rect, 2)


def draw_hud(surf, score, high_score, lives, speed_level, paused, font, small_font):
    hud_surf = pygame.Surface((SCREEN_W, 50), pygame.SRCALPHA)
    hud_surf.fill((0, 0, 0, 140))
    surf.blit(hud_surf, (0, 0))
    surf.blit(font.render(f"Score: {score}", True, WHITE), (10, 10))
    surf.blit(small_font.render(f"Best: {high_score}", True, GOLD), (10, 34))
    for i in range(MAX_LIVES):
        col = RED if i < lives else GREY
        hx = SCREEN_W - 30 - i * 30
        hy = 14
        pygame.draw.circle(surf, col, (hx - 5, hy), 7)
        pygame.draw.circle(surf, col, (hx + 5, hy), 7)
        pygame.draw.polygon(surf, col, [(hx - 12, hy + 4), (hx + 12, hy + 4), (hx, hy + 17)])
    surf.blit(small_font.render(f"Speed Lv.{speed_level}", True, (200, 200, 100)),
              (SCREEN_W // 2 - 35, 14))
    if paused:
        p_txt = font.render("PAUSED", True, (255, 220, 80))
        surf.blit(p_txt, (SCREEN_W // 2 - p_txt.get_width() // 2, SCREEN_H // 2 - 20))


def draw_game_over(surf, score, high_score, font, big_font, small_font):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surf.blit(overlay, (0, 0))
    go_txt = big_font.render("GAME OVER", True, RED)
    surf.blit(go_txt, (SCREEN_W // 2 - go_txt.get_width() // 2, 200))
    surf.blit(font.render(f"Your Score: {score}", True, WHITE),
              (SCREEN_W // 2 - font.size(f"Your Score: {score}")[0] // 2, 285))
    surf.blit(font.render(f"Best Score: {high_score}", True, GOLD),
              (SCREEN_W // 2 - font.size(f"Best Score: {high_score}")[0] // 2, 325))
    if score >= high_score and score > 0:
        t = small_font.render("NEW HIGH SCORE!", True, GOLD)
        surf.blit(t, (SCREEN_W // 2 - t.get_width() // 2, 365))
    btn_rect = pygame.Rect(SCREEN_W // 2 - 90, 420, 180, 50)
    pygame.draw.rect(surf, GREEN, btn_rect, border_radius=12)
    pygame.draw.rect(surf, WHITE, btn_rect, 3, border_radius=12)
    r_txt = font.render("RESTART", True, BLACK)
    surf.blit(r_txt, (btn_rect.centerx - r_txt.get_width() // 2,
                      btn_rect.centery - r_txt.get_height() // 2))
    quit_rect = pygame.Rect(SCREEN_W // 2 - 90, 490, 180, 45)
    pygame.draw.rect(surf, (180, 40, 40), quit_rect, border_radius=12)
    pygame.draw.rect(surf, WHITE, quit_rect, 3, border_radius=12)
    q_txt = font.render("QUIT", True, WHITE)
    surf.blit(q_txt, (quit_rect.centerx - q_txt.get_width() // 2,
                      quit_rect.centery - q_txt.get_height() // 2))
    return btn_rect, quit_rect


def draw_start_screen(surf, big_font, font, small_font):
    surf.fill(SKY_TOP)
    t1 = big_font.render("TEMPLE DASH", True, GOLD)
    surf.blit(t1, (SCREEN_W // 2 - t1.get_width() // 2, 160))
    t2 = small_font.render("A Python Pygame Adventure", True, (200, 180, 255))
    surf.blit(t2, (SCREEN_W // 2 - t2.get_width() // 2, 230))
    lines = [
        ("Left / Right", "Switch lanes"),
        ("SPACE",        "Jump"),
        ("P",            "Pause"),
        ("R",            "Restart"),
    ]
    y = 300
    for key, desc in lines:
        surf.blit(font.render(key, True, GOLD), (100, y))
        surf.blit(small_font.render(desc, True, WHITE), (260, y + 4))
        y += 38
    btn = pygame.Rect(SCREEN_W // 2 - 100, 500, 200, 55)
    pygame.draw.rect(surf, GREEN, btn, border_radius=14)
    pygame.draw.rect(surf, WHITE, btn, 3, border_radius=14)
    s_txt = font.render("START GAME", True, BLACK)
    surf.blit(s_txt, (btn.centerx - s_txt.get_width() // 2,
                      btn.centery - s_txt.get_height() // 2))
    sm = small_font.render("Collect coins - Dodge obstacles - Survive!", True, GREY)
    surf.blit(sm, (SCREEN_W // 2 - sm.get_width() // 2, 575))
    return btn


class Obstacle:
    def __init__(self, lane, speed):
        self.lane  = lane
        self.y     = ROAD_TOP + 20
        self.speed = speed
        self.alive = True

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_H + 60:
            self.alive = False

    def draw(self, surf):
        scale = lane_width_at_y(self.y)
        cx = int(lane_x_at_y(self.lane, self.y))
        draw_obstacle(surf, cx, int(self.y), int(50 * scale), int(60 * scale))

    def get_rect(self):
        scale = lane_width_at_y(self.y)
        cx = int(lane_x_at_y(self.lane, self.y))
        ow, oh = int(46 * scale), int(56 * scale)
        return pygame.Rect(cx - ow // 2, int(self.y) - oh, ow, oh)


class Coin:
    def __init__(self, lane, speed):
        self.lane  = lane
        self.y     = ROAD_TOP + 10
        self.speed = speed
        self.alive = True

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_H + 40:
            self.alive = False

    def draw(self, surf, frame):
        scale = lane_width_at_y(self.y)
        cx = int(lane_x_at_y(self.lane, self.y))
        draw_coin(surf, cx, int(self.y), max(6, int(14 * scale)), frame)

    def get_rect(self):
        scale = lane_width_at_y(self.y)
        cx = int(lane_x_at_y(self.lane, self.y))
        r = max(6, int(14 * scale))
        return pygame.Rect(cx - r, int(self.y) - r, r * 2, r * 2)


class TempleRunGame:
    def __init__(self, screen, fonts):
        self.screen = screen
        self.font, self.big_font, self.small_font = fonts
        self.high_score = 0
        self._restart_btn = None
        self._quit_btn    = None
        self._start_btn   = None
        self.state = "start"
        self._init_state()

    def _init_state(self):
        self.lane        = 1
        self.player_y    = GROUND_Y
        self.vy          = 0
        self.jumping     = False
        self.score       = 0
        self.lives       = MAX_LIVES
        self.frame       = 0
        self.speed       = BASE_SPEED
        self.speed_level = 1
        self.speed_timer = 0
        self.obstacles   = []
        self.coins       = []
        self.spawn_timer = 0
        self.spawn_gap   = random.randint(OBS_MIN_GAP, OBS_MAX_GAP)
        self.paused      = False
        self.invincible  = 0

    def reset(self):
        self._init_state()
        self._restart_btn = None
        self._quit_btn    = None
        self._start_btn   = None
        self.state = "playing"

    def handle_event(self, event):
        if self.state == "start":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self._start_btn and self._start_btn.collidepoint(event.pos):
                    self.reset()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self.reset()
            return

        if self.state == "gameover":
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self._restart_btn and self._restart_btn.collidepoint(event.pos):
                    self.reset()
                if self._quit_btn and self._quit_btn.collidepoint(event.pos):
                    pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self.reset()
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_p:
                self.paused = not self.paused
            if self.paused:
                return
            if event.key == pygame.K_LEFT and self.lane > 0:
                self.lane -= 1
            if event.key == pygame.K_RIGHT and self.lane < LANE_COUNT - 1:
                self.lane += 1
            if event.key == pygame.K_SPACE and not self.jumping:
                self.vy      = JUMP_VY
                self.jumping = True
                play(SND_JUMP)

    def update(self, dt_ms):
        if self.state != "playing" or self.paused:
            return
        self.frame += 1
        self.speed_timer += dt_ms
        if self.speed_timer >= SPEED_INTERVAL * 1000:
            self.speed_timer = 0
            self.speed += SPEED_INCREMENT
            self.speed_level += 1
        self.score += 1
        if self.jumping:
            self.vy       += GRAVITY
            self.player_y += self.vy
            if self.player_y >= GROUND_Y:
                self.player_y = GROUND_Y
                self.vy       = 0
                self.jumping  = False
        self.spawn_timer += 1
        if self.spawn_timer >= self.spawn_gap:
            self.spawn_timer = 0
            self.spawn_gap = random.randint(
                max(30, OBS_MIN_GAP - self.speed_level * 3),
                max(60, OBS_MAX_GAP - self.speed_level * 3))
            lane = random.randint(0, LANE_COUNT - 1)
            if random.random() < COIN_CHANCE:
                self.coins.append(Coin(lane, self.speed * 0.8))
            else:
                self.obstacles.append(Obstacle(lane, self.speed))
        for o in self.obstacles:
            o.speed = self.speed
            o.update()
        self.obstacles = [o for o in self.obstacles if o.alive]
        for c in self.coins:
            c.speed = self.speed * 0.8
            c.update()
        self.coins = [c for c in self.coins if c.alive]
        if self.invincible > 0:
            self.invincible -= 1
        player_cx   = LANE_XS[self.lane]
        player_rect = pygame.Rect(player_cx - PLAYER_W // 2,
                                  int(self.player_y) - PLAYER_H,
                                  PLAYER_W, PLAYER_H)
        hit_rect = player_rect.inflate(-10, -10)
        if self.invincible == 0:
            for obs in self.obstacles:
                if not self.jumping and obs.get_rect().colliderect(hit_rect):
                    self.lives -= 1
                    self.invincible = 90
                    obs.alive = False
                    if self.lives <= 0:
                        self.game_over()
                    break
        for coin in self.coins:
            if coin.get_rect().colliderect(player_rect):
                self.score += 50
                coin.alive = False
                play(SND_COIN)

    def game_over(self):
        play(SND_GAMEOVER)
        if self.score > self.high_score:
            self.high_score = self.score
        self.state = "gameover"
        self._restart_btn = None
        self._quit_btn    = None

    def draw(self):
        surf = self.screen
        surf.fill(BLACK)
        if self.state == "start":
            self._start_btn = draw_start_screen(
                surf, self.big_font, self.font, self.small_font)
            return
        draw_background(surf)
        for coin in self.coins:
            coin.draw(surf, self.frame)
        for obs in self.obstacles:
            obs.draw(surf)
        if self.invincible == 0 or (self.invincible // 6) % 2 == 0:
            draw_player(surf, LANE_XS[self.lane], int(self.player_y),
                        self.jumping, self.frame)
        draw_hud(surf, self.score, self.high_score, self.lives,
                 self.speed_level, self.paused, self.font, self.small_font)
        if self.state == "gameover":
            self._restart_btn, self._quit_btn = draw_game_over(
                surf, self.score, self.high_score,
                self.font, self.big_font, self.small_font)


async def main():
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Temple Dash - Python Game")
    clock = pygame.time.Clock()

    try:
        big_font   = pygame.font.SysFont("Arial Black", 48, bold=True)
        font       = pygame.font.SysFont("Arial", 26, bold=True)
        small_font = pygame.font.SysFont("Arial", 20)
    except Exception:
        big_font = small_font = font = pygame.font.Font(None, 36)

    game = TempleRunGame(screen, (font, big_font, small_font))

    while True:
        dt = clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit(); sys.exit()
            game.handle_event(event)
        game.update(dt)
        game.draw()
        pygame.display.flip()
        await asyncio.sleep(0)  # required for pygbag


asyncio.run(main())
