"""
Pygame 기반 뱀 게임 - 2인 경쟁 모드
- 플레이어 뱀: 주황색 머리, 초록색 몸
- AI 뱀: 파란색 머리, 하늘색 몸
- 먹이: 빨간 별 모양

실행:
  pip install pygame
  python snake.py

조작:
  ← → ↑ ↓ : 플레이어 뱀 방향 이동
  R : 게임 재시작
  ESC : 종료
"""

import pygame
import sys
import random
import math
from collections import deque

pygame.init()

# 설정
WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
FPS = 6  # 게임 속도 조정

# 색상
COLOR_BG = (20, 30, 40)
COLOR_GRID = (40, 50, 60)
COLOR_PLAYER_HEAD = (255, 140, 50)  # 플레이어 머리: 주황색
COLOR_PLAYER_BODY = (100, 200, 100)  # 플레이어 몸: 초록색
COLOR_AI_HEAD = (100, 150, 255)  # AI 머리: 파란색
COLOR_AI_BODY = (100, 220, 255)  # AI 몸: 하늘색
COLOR_FOOD = (255, 50, 50)
COLOR_TEXT = (200, 220, 255)

# 방향
DIR_UP = (0, -1)
DIR_DOWN = (0, 1)
DIR_LEFT = (-1, 0)
DIR_RIGHT = (1, 0)

screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Snake Game - 2P AI Battle")
clock = pygame.time.Clock()
font = pygame.font.SysFont('Arial', 18, bold=True)
pygame.key.set_repeat(150, 50)  # 방향 변경 반응속도: 초기 지연 150ms, 반복 50ms

class Snake:
    def __init__(self, start_x, start_y, head_color, body_color, initial_dir):
        self.body = deque([(start_x, start_y)])
        self.direction = initial_dir
        self.next_direction = initial_dir
        self.head_color = head_color
        self.body_color = body_color
        self.score = 0
        self.alive = True
    
    def update(self, food_pos, other_snake_body, walls=True):
        """뱀 상태 업데이트"""
        if not self.alive:
            return
        
        self.direction = self.next_direction
        
        # 새 머리 위치
        head_x, head_y = self.body[0]
        dx, dy = self.direction
        new_x = (head_x + dx) % GRID_WIDTH
        new_y = (head_y + dy) % GRID_HEIGHT
        new_head = (new_x, new_y)
        
        # 자신의 몸과 충돌
        if new_head in self.body:
            self.alive = False
            return
        
        # 다른 뱀과 충돌
        if new_head in other_snake_body:
            self.alive = False
            return
        
        self.body.appendleft(new_head)
        
        # 먹이 먹었는지
        if new_head == food_pos:
            self.score += 10
            return True  # 먹이 먹음
        else:
            self.body.pop()
            return False

class Game:
    def __init__(self):
        self.reset()
    
    def reset(self):
        """게임 초기화"""
        self.player_snake = Snake(
            GRID_WIDTH // 3, GRID_HEIGHT // 2,
            COLOR_PLAYER_HEAD, COLOR_PLAYER_BODY,
            DIR_RIGHT
        )
        self.ai_snake = Snake(
            2 * GRID_WIDTH // 3, GRID_HEIGHT // 2,
            COLOR_AI_HEAD, COLOR_AI_BODY,
            DIR_LEFT
        )
        self.foods = []  # 먼저 빈 리스트 초기화
        self.foods = [self.spawn_food() for _ in range(5)]  # 그 다음 먹이 5개 생성
        self.game_over = False
    
    def spawn_food(self):
        """먹이 위치 무작위 생성"""
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            pos = (x, y)
            foods_list = self.foods if hasattr(self, 'foods') else []
            if pos not in self.player_snake.body and pos not in self.ai_snake.body and pos not in foods_list:
                return pos
    
    def ai_move(self):
        """AI 뱀 자동 이동 (먹이 추적)"""
        head_x, head_y = self.ai_snake.body[0]
        
        # 가장 가까운 먹이 찾기
        if not self.foods:
            return
        
        nearest_food = min(self.foods, 
                          key=lambda f: abs(f[0] - head_x) + abs(f[1] - head_y))
        food_x, food_y = nearest_food
        
        # 모든 가능한 방향 후보
        possible_dirs = []
        opposite_dir = (-self.ai_snake.direction[0], -self.ai_snake.direction[1])
        
        # 모든 방향 검토 (현재 방향의 반대만 제외)
        for direction in [DIR_UP, DIR_DOWN, DIR_LEFT, DIR_RIGHT]:
            if direction != opposite_dir:
                possible_dirs.append(direction)
        
        # 음식 쪽으로 가는 방향 우선
        best_dirs = []
        for direction in possible_dirs:
            dx, dy = direction
            new_x = (head_x + dx) % GRID_WIDTH
            new_y = (head_y + dy) % GRID_HEIGHT
            distance = abs(new_x - food_x) + abs(new_y - food_y)
            best_dirs.append((distance, direction))
        
        if best_dirs:
            best_dirs.sort()
            self.ai_snake.next_direction = best_dirs[0][1]
    
    def update(self):
        """게임 업데이트"""
        if self.game_over:
            return
        
        self.ai_move()
        
        # 두 뱀 업데이트 (모든 먹이 위치 확인)
        for i, food in enumerate(self.foods):
            player_ate = self.player_snake.update(food, self.ai_snake.body)
            ai_ate = self.ai_snake.update(food, self.player_snake.body)
            
            if player_ate or ai_ate:
                self.foods[i] = self.spawn_food()
        
        # 게임 오버 체크
        if not self.player_snake.alive or not self.ai_snake.alive:
            self.game_over = True
    
    def draw(self):
        """화면 그리기"""
        screen.fill(COLOR_BG)
        
        # 그리드
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(screen, COLOR_GRID, (x, 0), (x, WINDOW_HEIGHT), 1)
        for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(screen, COLOR_GRID, (0, y), (WINDOW_WIDTH, y), 1)
        
        # 뱀 그리기
        self.draw_snake(self.player_snake)
        self.draw_snake(self.ai_snake)
        
        # 먹이 (5개)
        for food in self.foods:
            self.draw_star(food[0] * GRID_SIZE + GRID_SIZE // 2,
                          food[1] * GRID_SIZE + GRID_SIZE // 2,
                          COLOR_FOOD)
        
        # 점수
        p_score = font.render(f'You: {self.player_snake.score}', True, COLOR_PLAYER_HEAD)
        ai_score = font.render(f'AI: {self.ai_snake.score}', True, COLOR_AI_HEAD)
        screen.blit(p_score, (10, 10))
        screen.blit(ai_score, (WINDOW_WIDTH - 150, 10))
        
        # 게임 오버
        if self.game_over:
            if not self.player_snake.alive and not self.ai_snake.alive:
                msg = "DRAW! Press R to Restart"
                color = (255, 255, 100)
            elif not self.player_snake.alive:
                msg = "AI WINS! Press R to Restart"
                color = COLOR_AI_HEAD
            else:
                msg = "YOU WIN! Press R to Restart"
                color = COLOR_PLAYER_HEAD
            
            game_over_text = font.render(msg, True, color)
            screen.blit(game_over_text,
                       (WINDOW_WIDTH // 2 - game_over_text.get_width() // 2,
                        WINDOW_HEIGHT // 2))
        
        pygame.display.flip()
    
    def draw_snake(self, snake):
        """뱀 그리기"""
        for i, (sx, sy) in enumerate(snake.body):
            rect = pygame.Rect(sx * GRID_SIZE + 2, sy * GRID_SIZE + 2,
                              GRID_SIZE - 4, GRID_SIZE - 4)
            if i == 0:
                pygame.draw.rect(screen, snake.head_color, rect)
                pygame.draw.rect(screen, tuple(max(0, c - 50) for c in snake.head_color),
                               rect, 2)
            else:
                pygame.draw.rect(screen, snake.body_color, rect)
    
    def draw_star(self, cx, cy, color, size=7):
        """별 모양 그리기"""
        points = []
        for i in range(10):
            angle = math.pi * i / 5
            if i % 2 == 0:
                r = size
            else:
                r = size * 0.4
            x = cx + r * math.cos(angle - math.pi / 2)
            y = cy + r * math.sin(angle - math.pi / 2)
            points.append((x, y))
        pygame.draw.polygon(screen, color, points)

# 게임 실행
game = Game()

running = True
while running:
    clock.tick(FPS)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                if game.player_snake.direction != DIR_DOWN:
                    game.player_snake.next_direction = DIR_UP
            elif event.key == pygame.K_DOWN:
                if game.player_snake.direction != DIR_UP:
                    game.player_snake.next_direction = DIR_DOWN
            elif event.key == pygame.K_LEFT:
                if game.player_snake.direction != DIR_RIGHT:
                    game.player_snake.next_direction = DIR_LEFT
            elif event.key == pygame.K_RIGHT:
                if game.player_snake.direction != DIR_LEFT:
                    game.player_snake.next_direction = DIR_RIGHT
            elif event.key == pygame.K_r:
                game.reset()
            elif event.key == pygame.K_ESCAPE:
                running = False
    
    game.update()
    game.draw()

pygame.quit()
sys.exit()

