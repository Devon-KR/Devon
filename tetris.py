"""
간단한 테트리스 포팅 (Python + Pygame)
실행:
  pip install -r requirements.txt
  python tetris.py

조작:
  ← → : 이동
  ↓ : 소프트 드롭
  ↑ 또는 W : 회전
  Space : 하드 드롭
  P : 일시정지
  R : 재시작

저장: 최고점수는 'tetris_highscore.txt'에 저장됩니다.
"""
import pygame, sys, random, os

pygame.init()

COLS, ROWS = 10, 20
CELL = 28
WIDTH, HEIGHT = COLS*CELL, ROWS*CELL
FPS = 60

screen = pygame.display.set_mode((WIDTH+220, HEIGHT))
pygame.display.set_caption('Tetris (Pygame)')
font = pygame.font.SysFont('Arial', 18)
bigfont = pygame.font.SysFont('Arial', 36, bold=True)

TETROMINOS = {
    'I': [[0,0,0,0],[1,1,1,1],[0,0,0,0],[0,0,0,0]],
    'J': [[1,0,0],[1,1,1],[0,0,0]],
    'L': [[0,0,1],[1,1,1],[0,0,0]],
    'O': [[1,1],[1,1]],
    'S': [[0,1,1],[1,1,0],[0,0,0]],
    'T': [[0,1,0],[1,1,1],[0,0,0]],
    'Z': [[1,1,0],[0,1,1],[0,0,0]]
}
COLORS = {'I':(0,240,240),'J':(0,0,240),'L':(240,160,0),'O':(240,240,0),'S':(0,240,0),'T':(160,0,240),'Z':(240,0,0)}

def rotate(matrix):
    N = len(matrix)
    res = [[0]*N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            res[x][N-1-y] = matrix[y][x]
    return res

def tetromino_rotations(grid):
    rotations=[]
    m=[row[:] for row in grid]
    for _ in range(4):
        rotations.append(m)
        m = rotate(m)
    uniq=[]
    for r in rotations:
        if r not in uniq: uniq.append(r)
    return uniq

PIECES = {k:tetromino_rotations(v) for k,v in TETROMINOS.items()}

def create_matrix(w,h):
    return [[0]*w for _ in range(h)]

class Player:
    def __init__(self):
        self.reset()
    def reset(self):
        self.piece = None
        self.rot = 0
        self.matrix = None
        self.x = 0
        self.y = 0

arena = create_matrix(COLS, ROWS)
player = Player()
bag = []
def create_bag():
    keys=list(PIECES.keys())
    random.shuffle(keys)
    return keys

def next_random():
    global bag
    if not bag: bag = create_bag()
    return bag.pop()

def spawn():
    if player.piece is None:
        t = next_random()
    else:
        t = next_random()
    player.piece = t
    player.rot = 0
    player.matrix = PIECES[t][player.rot]
    player.y = 0
    player.x = (COLS - len(player.matrix[0]))//2
    if collide(player):
        return False
    return True

def collide(pl):
    m = pl.matrix; o_x = pl.x; o_y = pl.y
    for y in range(len(m)):
        for x in range(len(m[y])):
            if m[y][x]:
                ay = y+o_y; ax = x+o_x
                if ay<0 or ay>=ROWS or ax<0 or ax>=COLS: return True
                if arena[ay][ax]: return True
    return False

def merge(pl):
    m = pl.matrix; o_x = pl.x; o_y = pl.y
    for y in range(len(m)):
        for x in range(len(m[y])):
            if m[y][x]: arena[o_y+y][o_x+x] = pl.piece

score = 0; lines = 0; level = 0; highscore = 0
try:
    if os.path.exists('tetris_highscore.txt'):
        with open('tetris_highscore.txt','r') as f: highscore = int(f.read().strip() or 0)
except:
    highscore = 0

combo = 0; prev_cleared = 0

def arena_sweep():
    global lines, score, level, combo, prev_cleared, highscore
    cleared=0
    y=ROWS-1
    while y>=0:
        if all(arena[y][x] for x in range(COLS)):
            del arena[y]
            arena.insert(0,[0]*COLS)
            cleared+=1
            # do not decrement y, because rows shift
        else:
            y-=1
    if cleared>0:
        if prev_cleared>0: combo+=1
        else: combo=1
        prev_cleared = cleared
        base = (cleared*cleared)*100
        bonus = 1 + (combo-1)*0.5
        gained = int(base*bonus)
        lines += cleared
        score += gained
        level = lines//10
        if score>highscore:
            highscore = score
            with open('tetris_highscore.txt','w') as f: f.write(str(highscore))
    else:
        prev_cleared = 0

def hard_drop():
    while not collide(player): player.y+=1
    player.y-=1
    merge(player)
    arena_sweep()
    spawn()

def rotate_player():
    rots = PIECES[player.piece]
    player.rot = (player.rot+1)%len(rots)
    player.matrix = rots[player.rot]
    offset = 1
    while collide(player):
        player.x += offset
        offset = -(offset + (1 if offset>0 else -1))
        if abs(offset) > len(player.matrix[0]):
            player.rot = (player.rot-1)%len(rots)
            player.matrix = rots[player.rot]
            return

def draw_grid():
    for y in range(ROWS+1):
        pygame.draw.line(screen, (30,40,50), (0,y*CELL), (COLS*CELL,y*CELL), 1)
    for x in range(COLS+1):
        pygame.draw.line(screen, (30,40,50), (x*CELL,0), (x*CELL,ROWS*CELL), 1)

def draw():
    screen.fill((7,18,38))
    # board background
    pygame.draw.rect(screen, (10,20,35), (0,0,COLS*CELL,ROWS*CELL))
    draw_grid()
    # arena
    for y in range(ROWS):
        for x in range(COLS):
            v = arena[y][x]
            if v:
                pygame.draw.rect(screen, COLORS[v], (x*CELL,y*CELL,CELL-2,CELL-2))
    # ghost
    gx, gy = player.x, player.y
    while True:
        gy+=1
        tplayer = type('P',(object,),{'matrix':player.matrix,'x':gx,'y':gy})
        if collide(tplayer): gy-=1; break
    s = pygame.Surface((CELL-2,CELL-2), pygame.SRCALPHA)
    s.fill((255,255,255,60))
    for y in range(len(player.matrix)):
        for x in range(len(player.matrix[y])):
            if player.matrix[y][x]:
                screen.blit(s, ((gx+x)*CELL+1,(gy+y)*CELL+1))
    # player
    for y in range(len(player.matrix)):
        for x in range(len(player.matrix[y])):
            if player.matrix[y][x]:
                pygame.draw.rect(screen, COLORS[player.piece], ((player.x+x)*CELL+1,(player.y+y)*CELL+1,CELL-2,CELL-2))
    # side info
    sx = COLS*CELL + 12
    screen.blit(font.render(f'Score: {score}', True, (200,230,255)), (sx,20))
    screen.blit(font.render(f'Lines: {lines}', True, (200,230,255)), (sx,50))
    screen.blit(font.render(f'Level: {level}', True, (200,230,255)), (sx,80))
    screen.blit(font.render(f'Combo: {combo}', True, (200,230,255)), (sx,110))
    screen.blit(font.render(f'High: {highscore}', True, (200,230,255)), (sx,140))

clock = pygame.time.Clock()
pygame.key.set_repeat(150,70)

# initialize
spawn()

running=True; paused=False; drop_timer=0; drop_interval=1000
while running:
    dt = clock.tick(FPS)
    drop_timer += dt
    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            running=False
        elif event.type==pygame.KEYDOWN:
            if event.key==pygame.K_p:
                paused = not paused
            elif event.key==pygame.K_r:
                arena = create_matrix(COLS,ROWS); player.reset(); bag=[]; score=0; lines=0; level=0; combo=0; prev_cleared=0; spawn()
            elif not paused:
                if event.key==pygame.K_LEFT: player.x-=1;
                elif event.key==pygame.K_RIGHT: player.x+=1;
                elif event.key==pygame.K_DOWN: player.y+=1; if collide(player): player.y-=1; merge(player); arena_sweep(); spawn();
                elif event.key==pygame.K_UP or event.key==pygame.K_w: rotate_player();
                elif event.key==pygame.K_SPACE: hard_drop();
    # continuous key handling (hold)
    if not paused:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]: pass
    if not paused and drop_timer > max(100, 1000 - level*80):
        player.y += 1
        if collide(player):
            player.y -= 1
            merge(player)
            arena_sweep()
            if not spawn():
                running=False
        drop_timer = 0
    draw()
    pygame.display.flip()

pygame.quit()
sys.exit()
