import pygame
import sys
from random import randint, choice

LANES = [180, 250, 300]
GROUND_Y = 300
CEILING_Y = 180
WIDTH, HEIGHT = 800, 400

class GameObject:
    def __init__(self):
        self.is_alive = True

    def draw(self, surface):
        if hasattr(self, 'image') and hasattr(self, 'rect'):
            surface.blit(self.image, self.rect)

    def kill(self):
        self.is_alive = False

class Player(GameObject):
    def __init__(self):
        super().__init__() 

        self.walk = [
            pygame.image.load('graphics/player/player_walk_1.png').convert_alpha(),
            pygame.image.load('graphics/player/player_walk_2.png').convert_alpha()
        ]
        self.jump_img = pygame.image.load('graphics/player/jump.png').convert_alpha()

        self.index = 0
        self.image = self.walk[self.index]
        self.rect = self.image.get_rect(midbottom=(80, GROUND_Y))
        self.velocity_y = 0

        try:
            self.jump_sound = pygame.mixer.Sound('audio/jump.wav')
            self.jump_sound.set_volume(0.5)
        except:
            self.jump_sound = None

        self.space_was_pressed = False

    def input(self):
        keys = pygame.key.get_pressed()

        if keys[pygame.K_SPACE]:
            if not self.space_was_pressed:
                self.velocity_y = -8
                if self.jump_sound:
                    self.jump_sound.play()
            self.space_was_pressed = True
        else:
            self.space_was_pressed = False
            self.velocity_y += 1

        if self.velocity_y > 12:
            self.velocity_y = 12

    def move(self):
        self.rect.y += self.velocity_y

        if self.rect.bottom < CEILING_Y:
            self.rect.bottom = CEILING_Y
            self.velocity_y = 0

        if self.rect.bottom >= GROUND_Y:
            self.rect.bottom = GROUND_Y
            self.velocity_y = 0

    def animation(self):
        if self.rect.bottom < GROUND_Y:
            self.image = self.jump_img
        else:
            self.index += 0.1
            if self.index >= len(self.walk):
                self.index = 0
            self.image = self.walk[int(self.index)]

    def update(self):
        self.input()
        self.move()
        self.animation()

class Obstacle(GameObject):
    def __init__(self, type):
        super().__init__()

        if type == 'fly':
            self.frames = [
                pygame.image.load('graphics/fly/fly1.png').convert_alpha(),
                pygame.image.load('graphics/fly/fly2.png').convert_alpha()
            ]
            y = 210
        else:
            self.frames = [
                pygame.image.load('graphics/snail/snail1.png').convert_alpha(),
                pygame.image.load('graphics/snail/snail2.png').convert_alpha()
            ]
            y = GROUND_Y

        self.index = 0
        self.image = self.frames[self.index]
        self.rect = self.image.get_rect(midbottom=(randint(900, 1100), y))

    def update(self, speed):
        self.index += 0.1
        if self.index >= len(self.frames):
            self.index = 0

        self.image = self.frames[int(self.index)]
        self.rect.x -= speed

        if self.rect.x < -100:
            self.kill() 

class Coin(GameObject):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.image.load('graphics/coin.png').convert_alpha()
        self.rect = self.image.get_rect(midbottom=(x, y))

    def update(self, speed):
        self.rect.x -= speed
        if self.rect.x < -100:
            self.kill()

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Garden Glide")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font('font/Pixeltype.ttf', 50)

        self.sky = pygame.image.load('graphics/Sky.png').convert()
        self.ground = pygame.image.load('graphics/ground.png').convert()
        self.sky_x = 0
        self.ground_x = 0
        self.sky_speed = 1
        self.ground_speed = 4

        self.game_speed = 6
        self.target_speed = 6

        self.player = Player()
        self.obstacles = [] 
        self.coins = []

        self.game_active = False
        self.start_time = 0
        self.coin_score = 0
        self.score = 0

        self.coin_sound = pygame.mixer.Sound('audio/coin.wav')
        self.coin_sound.set_volume(0.5)
        self.game_music = 'audio/music.wav'
        try:
            pygame.mixer.music.load(self.game_music)
            pygame.mixer.music.play(-1)
        except:
            pass

        self.obstacle_timer = pygame.USEREVENT + 1
        pygame.time.set_timer(self.obstacle_timer, 1500)
        self.coin_timer = pygame.USEREVENT + 2
        pygame.time.set_timer(self.coin_timer, 1200)

    def play_game_music(self):
        try:
            pygame.mixer.music.load(self.game_music)
            pygame.mixer.music.play(-1)
        except:
            pass

    def update_speed(self):
        self.target_speed = 6 + (self.score // 15)
        if self.target_speed > 12:
            self.target_speed = 12
        self.game_speed += (self.target_speed - self.game_speed) * 0.05

    def is_safe_coin_position(self, x, y):
        SAFE_X = 150
        SAFE_Y = 80
        for obs in self.obstacles:
            if abs(obs.rect.x - x) < 60:
                return False
            if abs(obs.rect.x - x) < SAFE_X:
                if abs(obs.rect.bottom - y) < SAFE_Y:
                    return False
        return True

    def get_safe_lane(self):
        safe = []
        for lane in LANES:
            ok = True
            for obs in self.obstacles:
                if abs(obs.rect.bottom - lane) < 40:
                    ok = False
            if ok:
                safe.append(lane)
        return choice(safe) if safe else 250

    def spawn_coin_lane(self):
        start_x = 900
        y = self.get_safe_lane()
        for i in range(12):
            x = start_x + i * 35
            if self.is_safe_coin_position(x, y):
                self.coins.append(Coin(x, y))

    def coin_obstacle_collision(self):
        for coin in self.coins:
            for obs in self.obstacles:
                if coin.rect.colliderect(obs.rect):
                    coin.kill()

    def collision(self):
        for obs in self.obstacles:
            if self.player.rect.colliderect(obs.rect):
                self.obstacles.clear()
                pygame.mixer.music.stop()
                return False
        return True

    def coin_collision(self):
        hits = 0
        for coin in self.coins:
            if self.player.rect.colliderect(coin.rect):
                hits += 1
                coin.kill() 
                
        if hits > 0:
            self.coin_sound.play()
            self.coin_score += hits

    def reset(self):
        self.game_active = True
        self.start_time = pygame.time.get_ticks()
        self.coin_score = 0
        self.score = 0
        self.obstacles.clear()
        self.coins.clear()
        self.play_game_music()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

            if self.game_active:
                if event.type == self.obstacle_timer:
                    self.obstacles.append(Obstacle(choice(['fly', 'snail']))) 
                if event.type == self.coin_timer:
                    self.spawn_coin_lane()
            else:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    self.reset()

    def draw_background(self):
        self.sky_x -= self.sky_speed
        if self.sky_x <= -WIDTH: self.sky_x = 0
        self.screen.blit(self.sky, (self.sky_x, 0))
        self.screen.blit(self.sky, (self.sky_x + WIDTH, 0))

        self.ground_x -= self.ground_speed
        if self.ground_x <= -WIDTH: self.ground_x = 0
        self.screen.blit(self.ground, (self.ground_x, 300))
        self.screen.blit(self.ground, (self.ground_x + WIDTH, 300))

    def draw_menu(self):
        self.screen.fill((94, 129, 162))
        player_stand = pygame.image.load('graphics/player/player_stand.png').convert_alpha()
        player_stand = pygame.transform.rotozoom(player_stand, 0, 2)
        rect = player_stand.get_rect(center=(400, 200))
        title = self.font.render("Garden Glide", False, (111, 196, 169))
        self.screen.blit(player_stand, rect)
        self.screen.blit(title, title.get_rect(center=(400, 80)))

        if self.coin_score == 0:
            msg = self.font.render("Press SPACE", False, (255, 255, 255))
            self.screen.blit(msg, msg.get_rect(center=(400, 330)))
        else:
            score_txt = self.font.render(f"Score: {self.score}", False, (255, 255, 255))
            coin_txt = self.font.render(f"Coins: {self.coin_score}", False, (255, 215, 0))
            self.screen.blit(score_txt, score_txt.get_rect(center=(400, 330)))
            self.screen.blit(coin_txt, coin_txt.get_rect(center=(400, 360)))

    def draw_game(self):
        self.draw_background()
        self.update_speed()

        self.player.update()
        for obs in self.obstacles: obs.update(self.game_speed)
        for coin in self.coins: coin.update(self.game_speed)

        self.game_active = self.collision()
        self.coin_collision()
        self.coin_obstacle_collision()

        self.obstacles = [obs for obs in self.obstacles if obs.is_alive]
        self.coins = [coin for coin in self.coins if coin.is_alive]

        self.player.draw(self.screen)
        for obs in self.obstacles: obs.draw(self.screen)
        for coin in self.coins: coin.draw(self.screen)

        self.score = (pygame.time.get_ticks() - self.start_time) // 1000
        score_txt = self.font.render(f"Score: {self.score}", False, (50, 50, 50))
        coin_txt = self.font.render(f"Coins: {self.coin_score}", False, (255, 215, 0))
        self.screen.blit(score_txt, (300, 20))
        self.screen.blit(coin_txt, (300, 70))

    def run(self):
        while True:
            self.handle_events()
            if self.game_active:
                self.draw_game()
            else:
                self.draw_menu()
            pygame.display.update()
            self.clock.tick(60)

if __name__ == "__main__":
    Game().run()