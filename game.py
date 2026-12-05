# pyright: reportUndefinedVariable=false
import pgzrun
import pygame
import random

WIDTH = 900
HEIGHT = 550
MAX_LIVES = 3

# background stars: [x, y, size]
stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3)]
         for _ in range(80)]

player = Actor('player', (WIDTH // 2, HEIGHT - 60))
blackhole = Actor('blackhole', (WIDTH // 2, 170))

def make_saturn(extra=False):
    s = Actor('saturn', (random.randint(30, WIDTH - 30), 0))
    s.extra = extra
    return s

def make_meteor(extra=False):
    m = Actor('meteor', (random.randint(40, WIDTH - 40), -60))
    m.extra = extra
    return m

saturns = [make_saturn()]
meteors = [make_meteor()]

score = 0
lives = MAX_LIVES
game_over = False
speed = 4
player_speed = 8
meteor_speed = 2.5
message = ""
message_timer = 0
flash_timer = 0
particles = []   # [x, y, vx, vy, life, color]
pulse = 0

# black hole skill
SKILL_NEED = 10        # saturns to collect to unlock
SKILL_DURATION = 10    # seconds
MAX_EXTRAS = 30        # max extra objects on screen during the skill
skill_charge = 0
skill_active = False
skill_time = 0
spawn_timer = 0
swallowed = 0
suck_cooldown = 0

praises = ["Great!", "Awesome!", "Nice catch!", "Super fast!"]
taunts = ["Too slow!", "Missed it!", "Try again!", "Oops!"]

FIRE = [(255, 160, 40), (255, 90, 30), (255, 220, 100)]
VOID = [(170, 100, 255), (255, 255, 255), (120, 60, 220)]

def draw():
    screen.fill((5, 5, 25))
    for x, y, size in stars:
        b = 100 + size * 50
        screen.draw.filled_circle((x, y), size, (b, b, b))

    if skill_active:
        # pulsing glow rings
        for i in range(4):
            r = 90 + ((pulse * 2 + i * 25) % 100)
            c = max(0, 255 - (r - 90) * 2)
            screen.draw.circle(blackhole.pos, r, (c, c // 2, min(255, c + 40)))
        blackhole.draw()

    for p in particles:
        radius = max(1, p[4] // 5)
        screen.draw.filled_circle((p[0], p[1]), radius, p[5])

    player.draw()
    for s in saturns:
        s.draw()
    for m in meteors:
        m.draw()

    for i in range(MAX_LIVES):
        if i < lives:
            screen.blit('heart', (10 + i * 38, 10))
        else:
            screen.blit('heart_empty', (10 + i * 38, 10))
    screen.draw.text(f"Score: {score}", (10, 50), fontsize=30)

    # skill bar
    screen.draw.rect(Rect(10, 85, 150, 14), (200, 200, 255))
    if skill_active:
        fill = int(150 * skill_time / SKILL_DURATION)
        screen.draw.filled_rect(Rect(10, 85, fill, 14), (255, 160, 40))
        screen.draw.text(f"BLACK HOLE {skill_time:.1f}s", (170, 82),
                         fontsize=24, color=(255, 180, 60))
        screen.draw.text(f"SWALLOWED: {swallowed}", (WIDTH - 220, 15),
                         fontsize=32, color=(200, 150, 255))
    else:
        fill = int(150 * skill_charge / SKILL_NEED)
        screen.draw.filled_rect(Rect(10, 85, fill, 14), (150, 90, 255))
        screen.draw.text(f"Skill {skill_charge}/{SKILL_NEED}", (170, 82),
                         fontsize=24, color="white")

    if message_timer > 0:
        screen.draw.text(message, center=(WIDTH // 2, 150),
                         fontsize=40, color="yellow")

    # red flash border when hit by a meteor
    if flash_timer > 0:
        for t in range(0, 12, 3):
            screen.draw.rect(Rect(t, t, WIDTH - 2 * t, HEIGHT - 2 * t), (255, 40, 40))

    if game_over:
        screen.draw.text("GAME OVER", center=(WIDTH // 2, HEIGHT // 2),
                         fontsize=80, color="red")
        screen.draw.text("Press R to restart",
                         center=(WIDTH // 2, HEIGHT // 2 + 60),
                         fontsize=36, color="white")

def reset_saturn(s):
    s.x = random.randint(30, WIDTH - 30)
    s.y = 0

def reset_meteor(m):
    m.x = random.randint(40, WIDTH - 40)
    m.y = -60

def explode(x, y, colors, amount=30):
    if len(particles) > 400:
        return
    for _ in range(amount):
        v = random.uniform(1, 5)
        vec = pygame.math.Vector2(v, 0).rotate(random.uniform(0, 360))
        particles.append([x, y, vec.x, vec.y,
                          random.randint(15, 30), random.choice(colors)])

def restart():
    global score, lives, game_over, speed, player_speed, meteor_speed
    global message, message_timer, flash_timer
    global skill_charge, skill_active, skill_time, spawn_timer, swallowed
    score = 0
    lives = MAX_LIVES
    game_over = False
    speed = 4
    player_speed = 8
    meteor_speed = 2.5
    message = ""
    message_timer = 0
    flash_timer = 0
    skill_charge = 0
    skill_active = False
    skill_time = 0
    spawn_timer = 0
    swallowed = 0
    particles.clear()
    player.x = WIDTH // 2
    saturns[:] = [make_saturn()]
    meteors[:] = [make_meteor()]

def on_key_down(key):
    if key == keys.R and game_over:
        restart()
    if key == keys.F:
        pygame.display.toggle_fullscreen()   # toggle fullscreen

def lose_life():
    global lives, game_over
    lives -= 1
    if lives <= 0:
        game_over = True
        sounds.gameover.play()

def add_score(points):
    global score, speed, player_speed, meteor_speed
    score += points
    speed = min(4 + score * 0.25, 10)
    player_speed = min(8 + score * 0.2, 14)
    meteor_speed = min(2.5 + score * 0.1, 5)

def pull_to_hole(obj, base):
    """Spiral an object into the black hole. Returns distance to the hole."""
    dx = blackhole.x - obj.x
    dy = blackhole.y - obj.y
    dist = max((dx * dx + dy * dy) ** 0.5, 1)
    strength = base + 400 / dist          # faster when closer
    swirl = min(4, dist / 40)             # sideways push = spiral
    obj.x += dx / dist * strength - dy / dist * swirl
    obj.y += dy / dist * strength + dx / dist * swirl
    return dist

def play_suck():
    global suck_cooldown
    if suck_cooldown <= 0:
        sounds.suck.play()
        suck_cooldown = 0.08

def spawn_extra():
    """Spawn an extra object from a random edge of the screen."""
    obj = make_saturn(True) if random.random() < 0.6 else make_meteor(True)
    side = random.choice(["top", "left", "right"])
    if side == "top":
        obj.x, obj.y = random.randint(0, WIDTH), -20
    elif side == "left":
        obj.x, obj.y = -20, random.randint(0, HEIGHT // 2)
    else:
        obj.x, obj.y = WIDTH + 20, random.randint(0, HEIGHT // 2)
    if isinstance(obj, Actor) and obj.image == 'saturn':
        saturns.append(obj)
    else:
        meteors.append(obj)

def end_skill():
    global skill_active, message, message_timer
    skill_active = False
    saturns[:] = [s for s in saturns if not s.extra]
    meteors[:] = [m for m in meteors if not m.extra]
    message = f"Swallowed {swallowed}!"
    message_timer = 120

def update(dt):
    global message, message_timer, flash_timer, pulse
    global skill_charge, skill_active, skill_time, spawn_timer, swallowed, suck_cooldown

    pulse += 1
    if suck_cooldown > 0:
        suck_cooldown -= dt

    # stars keep moving
    for star in stars:
        star[1] += star[2] * 0.5
        if star[1] > HEIGHT:
            star[1] = 0
            star[0] = random.randint(0, WIDTH)

    # particles keep moving
    for p in particles:
        p[0] += p[2]
        p[1] += p[3]
        p[4] -= 1
    particles[:] = [p for p in particles if p[4] > 0]

    if flash_timer > 0:
        flash_timer -= 1

    if game_over:
        return

    if message_timer > 0:
        message_timer -= 1

    # skill countdown + flood of extra objects
    if skill_active:
        blackhole.angle += 4   # spin
        skill_time -= dt
        spawn_timer -= dt
        if spawn_timer <= 0 and len(saturns) + len(meteors) < MAX_EXTRAS:
            spawn_extra()
            spawn_timer = 0.12
        if skill_time <= 0:
            end_skill()

    # move left and right with arrow keys
    if keyboard.left:
        player.x -= player_speed
    if keyboard.right:
        player.x += player_speed
    player.x = max(30, min(WIDTH - 30, player.x))

    # --- Saturns ---
    for s in saturns[:]:
        if not skill_active:
            s.y += speed
        if s.colliderect(player):
            add_score(1)
            message = random.choice(praises)
            message_timer = 60
            sounds.collect.play()
            if s.extra:
                saturns.remove(s)
            else:
                reset_saturn(s)
            if not skill_active:
                skill_charge += 1
                if skill_charge >= SKILL_NEED:
                    skill_charge = 0
                    skill_active = True
                    skill_time = SKILL_DURATION
                    spawn_timer = 0
                    swallowed = 0
                    message = "BLACK HOLE!"
                    message_timer = 90
                    sounds.blackhole.play()
        elif skill_active:
            s.angle += 8
            if pull_to_hole(s, 5) < 30:          # swallowed
                add_score(1)
                swallowed += 1
                explode(s.x, s.y, VOID, 12)
                play_suck()
                if s.extra:
                    saturns.remove(s)
                else:
                    reset_saturn(s)
        elif s.y > HEIGHT:
            message = random.choice(taunts)
            message_timer = 60
            sounds.miss.play()
            reset_saturn(s)
            lose_life()
            if game_over:
                return

    # --- Meteors (dodge them!) ---
    for m in meteors[:]:
        if skill_active:
            # pulled into the black hole, no damage
            m.angle += 10
            if pull_to_hole(m, 4) < 30:
                add_score(2)
                swallowed += 1
                explode(m.x, m.y, VOID, 15)
                play_suck()
                if m.extra:
                    meteors.remove(m)
                else:
                    reset_meteor(m)
            continue

        m.y += meteor_speed
        m.angle += 2   # spin

        # fire trail
        particles.append([m.x + random.randint(-8, 8), m.y - 20,
                          random.uniform(-0.3, 0.3), -1,
                          random.randint(10, 18), (255, 140, 30)])

        # smaller hitbox so it feels fair
        if abs(m.x - player.x) < 40 and abs(m.y - player.y) < 55:
            explode(m.x, m.y, FIRE)
            sounds.hit.play()
            flash_timer = 15
            message = "Ouch!"
            message_timer = 40
            reset_meteor(m)
            lose_life()
            if game_over:
                return
        elif m.y > HEIGHT + 60:
            reset_meteor(m)

pgzrun.go()