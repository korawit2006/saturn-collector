# pyright: reportUndefinedVariable=false
# ^ บอก VS Code ให้เลิกขีดเหลืองกับ Actor, screen, keyboard ฯลฯ (Pygame Zero สร้างให้ตอนรัน)
import pgzrun      # ไลบรารีเกม Pygame Zero (ตัวรันเกมหลัก)
import pygame      # ใช้เพิ่มเติม: สลับเต็มจอ และคำนวณเวกเตอร์ให้อนุภาคกระจาย
import random      # ไว้สุ่มตำแหน่ง ข้อความ และสิ่งของ

# ==================== ตั้งค่าเกม ====================
WIDTH = 900          # ความกว้างหน้าจอ
HEIGHT = 550         # ความสูงหน้าจอ
MAX_LIVES = 3        # จำนวนชีวิตสูงสุด (ใช้วาดหัวใจด้วย)

# ดวงดาวพื้นหลัง: เก็บเป็นลิสต์ซ้อนลิสต์ แต่ละดวงคือ [x, y, ขนาด]
# ใช้ list comprehension สร้าง 80 ดวงในบรรทัดเดียว (ตัวแปร _ แปลว่าไม่ใช้ค่านับ)
stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3)]
         for _ in range(80)]

# ==================== สร้างวัตถุในเกม ====================
player = Actor('player', (WIDTH // 2, HEIGHT - 60))   # นักบิน อยู่กลางจอด้านล่าง
blackhole = Actor('blackhole', (WIDTH // 2, 170))     # หลุมดำ อยู่กลางจอค่อนไปด้านบน

def make_saturn(extra=False):
    """สร้างดาวเสาร์ 1 ดวง (extra=True คือดวงพิเศษที่โผล่มาตอนใช้สกิล)"""
    s = Actor('saturn', (random.randint(30, WIDTH - 30), 0))   # เริ่มบนสุด x สุ่ม
    s.extra = extra          # แนบป้ายบอกว่าเป็นดวงพิเศษหรือไม่ (ไว้ลบทิ้งตอนสกิลจบ)
    return s                 # ส่งวัตถุที่สร้างกลับไปให้ผู้เรียกใช้

def make_meteor(extra=False):
    """สร้างอุกกาบาต 1 ก้อน (extra=True คือก้อนพิเศษตอนใช้สกิล)"""
    m = Actor('meteor', (random.randint(40, WIDTH - 40), -60))  # เริ่มเหนือจอเล็กน้อย
    m.extra = extra
    return m

# ใช้ลิสต์เก็บดาวเสาร์/อุกกาบาต เพราะตอนใช้สกิลจะมีหลายชิ้นพร้อมกัน
saturns = [make_saturn()]    # เริ่มเกมมีดาวเสาร์ 1 ดวง
meteors = [make_meteor()]    # เริ่มเกมมีอุกกาบาต 1 ก้อน

# ==================== ตัวแปรสถานะเกม ====================
score = 0                # คะแนน
lives = MAX_LIVES        # ชีวิตที่เหลือ
game_over = False        # True เมื่อเกมจบ
speed = 4                # ความเร็วที่ดาวเสาร์ตก
player_speed = 8         # ความเร็วที่นักบินเดิน
meteor_speed = 2.5       # ความเร็วที่อุกกาบาตตก
message = ""             # ข้อความที่โชว์กลางจอ
message_timer = 0        # นับถอยหลังว่าข้อความจะโชว์อีกกี่เฟรม
flash_timer = 0          # นับถอยหลังเอฟเฟกต์ขอบจอแดงตอนโดนชน
particles = []           # อนุภาคประกายไฟ เก็บเป็น [x, y, vx, vy, อายุ, สี]
pulse = 0                # ตัวนับเฟรม ไว้ทำวงแหวนหลุมดำเต้นเป็นจังหวะ

# ==================== ตัวแปรของสกิลหลุมดำ ====================
SKILL_NEED = 10          # ต้องเก็บดาวเสาร์กี่ดวงถึงจะเปิดสกิล
SKILL_DURATION = 10      # สกิลอยู่นานกี่วินาที
MAX_EXTRAS = 30          # จำนวนของพิเศษสูงสุดบนจอ (กันเครื่องกระตุก)
skill_charge = 0         # เก็บดาวเสาร์ไปแล้วกี่ดวง (พลังสะสม)
skill_active = False     # True ตอนสกิลกำลังทำงาน
skill_time = 0           # เวลาสกิลที่เหลือ (วินาที)
spawn_timer = 0          # นับถอยหลังก่อนปล่อยของพิเศษชิ้นต่อไป
swallowed = 0            # นับว่าหลุมดำดูดไปแล้วกี่ชิ้น
suck_cooldown = 0        # กันเสียงดูดดังซ้อนกันถี่เกินไป

# รายการข้อความ ไว้สุ่มด้วย random.choice
praises = ["lnw!", "lnw!", "lnw!", "Superlnw!"]
taunts = ["Too slow!", "Missed it!", "Try again!", "Oops!"]

# รายการสี (R, G, B) ของประกาย: FIRE = สีไฟ, VOID = สีม่วงของหลุมดำ
FIRE = [(255, 160, 40), (255, 90, 30), (255, 220, 100)]
VOID = [(170, 100, 255), (255, 255, 255), (120, 60, 220)]


def draw():
    """วาดทุกอย่างลงจอ (Pygame Zero เรียกให้เองทุกเฟรม) วาดก่อน = อยู่ชั้นล่าง"""
    screen.fill((5, 5, 25))                      # ระบายพื้นหลังสีน้ำเงินเข้ม (ล้างภาพเฟรมก่อน)
    for x, y, size in stars:                     # วนวาดดวงดาวทีละดวง
        b = 100 + size * 50                      # ดาวใหญ่สว่างกว่า ดาวเล็กหม่นกว่า
        screen.draw.filled_circle((x, y), size, (b, b, b))   # วาดวงกลมสีเทา/ขาว

    if skill_active:                             # วาดหลุมดำเฉพาะตอนสกิลทำงาน
        for i in range(4):                       # วงแหวนเรืองแสง 4 วง
            r = 90 + ((pulse * 2 + i * 25) % 100)   # รัศมีขยายออกเรื่อย ๆ แล้ววนกลับ (% คือเศษจากการหาร)
            c = max(0, 255 - (r - 90) * 2)       # ยิ่งไกลจากหลุมดำ ยิ่งจางลง
            screen.draw.circle(blackhole.pos, r, (c, c // 2, min(255, c + 40)))  # วาดเส้นวงกลมสีส้มอมม่วง
        blackhole.draw()                         # วาดรูปหลุมดำทับตรงกลาง

    for p in particles:                          # วาดประกายไฟ/อนุภาคทีละจุด
        radius = max(1, p[4] // 5)               # อายุเหลือน้อย = จุดเล็กลง (เล็กสุด 1)
        screen.draw.filled_circle((p[0], p[1]), radius, p[5])

    player.draw()                                # วาดนักบิน
    for s in saturns:                            # วาดดาวเสาร์ทุกดวงในลิสต์
        s.draw()
    for m in meteors:                            # วาดอุกกาบาตทุกก้อนในลิสต์
        m.draw()

    for i in range(MAX_LIVES):                   # วาดหัวใจตามจำนวนชีวิตสูงสุด
        if i < lives:
            screen.blit('heart', (10 + i * 38, 10))        # ชีวิตที่ยังเหลือ = หัวใจแดง
        else:
            screen.blit('heart_empty', (10 + i * 38, 10))  # ชีวิตที่เสียไป = หัวใจเทา
    screen.draw.text(f"Score: {score}", (10, 50), fontsize=30)   # แสดงคะแนน

    # ---- แถบสกิล ----
    screen.draw.rect(Rect(10, 85, 150, 14), (200, 200, 255))     # วาดกรอบแถบ (กว้าง 150 สูง 14)
    if skill_active:
        fill = int(150 * skill_time / SKILL_DURATION)            # ความยาวแถบ = สัดส่วนเวลาที่เหลือ
        screen.draw.filled_rect(Rect(10, 85, fill, 14), (255, 160, 40))   # ระบายแถบสีส้ม (ลดลงเรื่อย ๆ)
        screen.draw.text(f"BLACK HOLE {skill_time:.1f}s", (170, 82),
                         fontsize=24, color=(255, 180, 60))      # โชว์เวลา (:.1f = ทศนิยม 1 ตำแหน่ง)
        screen.draw.text(f"SWALLOWED: {swallowed}", (WIDTH - 220, 15),
                         fontsize=32, color=(200, 150, 255))     # โชว์จำนวนที่ดูดไปแล้ว
    else:
        fill = int(150 * skill_charge / SKILL_NEED)              # ความยาวแถบ = สัดส่วนพลังที่สะสม
        screen.draw.filled_rect(Rect(10, 85, fill, 14), (150, 90, 255))   # แถบสีม่วง (เพิ่มขึ้นเรื่อย ๆ)
        screen.draw.text(f"Skill {skill_charge}/{SKILL_NEED}", (170, 82),
                         fontsize=24, color="white")

    if message_timer > 0:                        # ถ้ายังมีเวลาเหลือ ให้โชว์ข้อความกลางจอ
        screen.draw.text(message, center=(WIDTH // 2, 150),
                         fontsize=40, color="yellow")

    # ขอบจอสีแดงวาบตอนโดนอุกกาบาต
    if flash_timer > 0:
        for t in range(0, 12, 3):                # วาดกรอบซ้อนกัน 4 ชั้น (t = 0, 3, 6, 9)
            screen.draw.rect(Rect(t, t, WIDTH - 2 * t, HEIGHT - 2 * t), (255, 40, 40))

    if game_over:                                # ถ้าเกมจบ โชว์ข้อความ GAME OVER
        screen.draw.text("GAME OVER", center=(WIDTH // 2, HEIGHT // 2),
                         fontsize=80, color="red")
        screen.draw.text("Press R to restart",
                         center=(WIDTH // 2, HEIGHT // 2 + 60),
                         fontsize=36, color="white")


def reset_saturn(s):
    """ย้ายดาวเสาร์ s กลับไปบนสุดของจอ ตำแหน่ง x สุ่มใหม่"""
    s.x = random.randint(30, WIDTH - 30)
    s.y = 0

def reset_meteor(m):
    """ย้ายอุกกาบาต m กลับไปเหนือจอ ตำแหน่ง x สุ่มใหม่"""
    m.x = random.randint(40, WIDTH - 40)
    m.y = -60

def explode(x, y, colors, amount=30):
    """สร้างประกายระเบิดที่ตำแหน่ง (x, y) จำนวน amount จุด สุ่มสีจากลิสต์ colors"""
    if len(particles) > 400:                     # ถ้าอนุภาคเยอะเกินไป ไม่สร้างเพิ่ม (กันเครื่องกระตุก)
        return
    for _ in range(amount):
        v = random.uniform(1, 5)                 # สุ่มความเร็วของแต่ละจุด
        vec = pygame.math.Vector2(v, 0).rotate(random.uniform(0, 360))   # หมุนทิศทางไปมุมสุ่ม 0-360 องศา
        particles.append([x, y, vec.x, vec.y,    # [ตำแหน่ง x, y, ความเร็วแนวนอน, แนวตั้ง,
                          random.randint(15, 30), random.choice(colors)])  #  อายุ (เฟรม), สี]

def restart():
    """รีเซ็ตทุกอย่างกลับเป็นค่าเริ่มต้น เพื่อเล่นรอบใหม่"""
    global score, lives, game_over, speed, player_speed, meteor_speed
    global message, message_timer, flash_timer
    global skill_charge, skill_active, skill_time, spawn_timer, swallowed
    # global = ขอแก้ตัวแปรที่ประกาศไว้นอกฟังก์ชัน (ถ้าไม่ใส่ Python จะสร้างตัวแปรใหม่ในฟังก์ชันแทน)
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
    particles.clear()                            # ล้างอนุภาคทั้งหมด
    player.x = WIDTH // 2                        # วางนักบินกลับกลางจอ
    saturns[:] = [make_saturn()]                 # แทนที่ข้อมูลในลิสต์เดิมด้วยดาวดวงใหม่ 1 ดวง
    meteors[:] = [make_meteor()]                 # (ใช้ [:] เพื่อแก้ลิสต์เดิม ไม่ได้สร้างลิสต์ใหม่)

def on_key_down(key):
    """Pygame Zero เรียกตอนกดปุ่ม (ทำงาน 1 ครั้งต่อการกด 1 ครั้ง)"""
    if key == keys.R and game_over:              # กด R ตอนเกมจบ = เริ่มใหม่
        restart()
    if key == keys.F:                            # กด F = สลับโหมดเต็มจอ/หน้าต่าง
        pygame.display.toggle_fullscreen()

def lose_life():
    """ลดชีวิต 1 ครั้ง ถ้าหมดให้เกมจบ"""
    global lives, game_over
    lives -= 1
    if lives <= 0:
        game_over = True
        sounds.gameover.play()                   # เล่นเสียงจากไฟล์ sounds/gameover.wav

def add_score(points):
    """เพิ่มคะแนน และปรับความเร็วเกมให้เร็วขึ้นตามคะแนน"""
    global score, speed, player_speed, meteor_speed
    score += points
    # min(ค่า, เพดาน) = ใช้ค่าที่น้อยกว่า ทำให้ความเร็วไม่เกินเพดาน
    speed = min(4 + score * 0.25, 10)            # ดาวเสาร์เร็วขึ้น สูงสุด 10
    player_speed = min(8 + score * 0.2, 14)      # นักบินเร็วขึ้นตาม สูงสุด 14 (จะได้ตามทัน)
    meteor_speed = min(2.5 + score * 0.1, 5)     # อุกกาบาตเร็วขึ้นช้ากว่า สูงสุด 5

def pull_to_hole(obj, base):
    """ดูดวัตถุ obj เข้าหาหลุมดำเป็นเกลียว แล้วคืนค่าระยะห่างจากหลุมดำ"""
    dx = blackhole.x - obj.x                     # ผลต่างแนวนอนจากวัตถุไปหลุมดำ
    dy = blackhole.y - obj.y                     # ผลต่างแนวตั้ง
    dist = max((dx * dx + dy * dy) ** 0.5, 1)    # ระยะห่าง = สูตรพีทาโกรัส (max กันหารด้วย 0)
    strength = base + 400 / dist                 # แรงดูด: ยิ่งใกล้ยิ่งแรง (หารด้วยระยะ)
    swirl = min(4, dist / 40)                    # แรงผลักด้านข้าง ทำให้วัตถุเคลื่อนเป็นเกลียว
    obj.x += dx / dist * strength - dy / dist * swirl   # ขยับแนวนอน: เข้าหาหลุม + หมุนวน
    obj.y += dy / dist * strength + dx / dist * swirl   # ขยับแนวตั้ง: เข้าหาหลุม + หมุนวน
    return dist                                  # ส่งระยะกลับไปเช็กว่าถูกกลืนหรือยัง

def play_suck():
    """เล่นเสียงดูด แต่จำกัดไม่ให้ดังซ้อนกันถี่เกินไป"""
    global suck_cooldown
    if suck_cooldown <= 0:                       # เล่นได้เมื่อคูลดาวน์หมดแล้ว
        sounds.suck.play()
        suck_cooldown = 0.08                     # รอ 0.08 วินาทีก่อนเล่นเสียงต่อไปได้

def spawn_extra():
    """ปล่อยของพิเศษ 1 ชิ้นจากขอบจอแบบสุ่ม (ใช้ตอนสกิลทำงาน)"""
    # สุ่ม 60% เป็นดาวเสาร์ ที่เหลือ 40% เป็นอุกกาบาต
    obj = make_saturn(True) if random.random() < 0.6 else make_meteor(True)
    side = random.choice(["top", "left", "right"])   # สุ่มว่าจะมาจากขอบด้านไหน
    if side == "top":
        obj.x, obj.y = random.randint(0, WIDTH), -20            # จากด้านบน
    elif side == "left":
        obj.x, obj.y = -20, random.randint(0, HEIGHT // 2)      # จากซ้าย
    else:
        obj.x, obj.y = WIDTH + 20, random.randint(0, HEIGHT // 2)   # จากขวา
    if isinstance(obj, Actor) and obj.image == 'saturn':   # เช็กชื่อรูปว่าเป็นดาวเสาร์ไหม
        saturns.append(obj)                      # ใส่ลิสต์ดาวเสาร์
    else:
        meteors.append(obj)                      # ไม่ใช่ = ใส่ลิสต์อุกกาบาต

def end_skill():
    """จบสกิล: ปิดหลุมดำ ลบของพิเศษทิ้ง และสรุปจำนวนที่ดูดได้"""
    global skill_active, message, message_timer
    skill_active = False
    # เก็บไว้เฉพาะชิ้นที่ไม่ใช่ extra (เหลือดาวเสาร์/อุกกาบาตตัวหลัก)
    saturns[:] = [s for s in saturns if not s.extra]
    meteors[:] = [m for m in meteors if not m.extra]
    message = f"Swallowed {swallowed}!"
    message_timer = 120                          # โชว์ประมาณ 2 วินาที


def update(dt):
    """คำนวณการเคลื่อนที่และกติกา (เรียกทุกเฟรม; dt = เวลาที่ผ่านไปจากเฟรมก่อน หน่วยวินาที)"""
    global message, message_timer, flash_timer, pulse
    global skill_charge, skill_active, skill_time, spawn_timer, swallowed, suck_cooldown

    pulse += 1                                   # นับเฟรมไว้ทำแอนิเมชันวงแหวน
    if suck_cooldown > 0:
        suck_cooldown -= dt                      # คูลดาวน์เสียงดูดลดลงตามเวลาจริง

    # ---- ดวงดาวพื้นหลังเลื่อนลง (ทำงานแม้เกมจบ) ----
    for star in stars:
        star[1] += star[2] * 0.5                 # ดาวใหญ่ (size มาก) เลื่อนเร็วกว่า ให้ดูมีมิติ
        if star[1] > HEIGHT:                     # หลุดขอบล่างแล้ว
            star[1] = 0                          # วนกลับไปบนสุด
            star[0] = random.randint(0, WIDTH)   # และสุ่มตำแหน่ง x ใหม่

    # ---- อนุภาคเคลื่อนที่ ----
    for p in particles:
        p[0] += p[2]                             # x เพิ่มตามความเร็วแนวนอน
        p[1] += p[3]                             # y เพิ่มตามความเร็วแนวตั้ง
        p[4] -= 1                                # อายุลดลง 1
    particles[:] = [p for p in particles if p[4] > 0]   # ลบอนุภาคที่อายุหมดแล้ว

    if flash_timer > 0:
        flash_timer -= 1                         # ขอบแดงค่อย ๆ หมดเวลา

    if game_over:                                # เกมจบแล้ว ไม่ต้องคำนวณเกมต่อ
        return

    if message_timer > 0:
        message_timer -= 1                       # นับถอยหลังเวลาโชว์ข้อความ

    # ---- จัดการสกิลหลุมดำ ----
    if skill_active:
        blackhole.angle += 4                     # หมุนหลุมดำ
        skill_time -= dt                         # เวลาสกิลลดตามเวลาจริง
        spawn_timer -= dt                        # นับถอยหลังปล่อยของชิ้นต่อไป
        # ถึงเวลาปล่อย และของบนจอยังไม่เกินจำนวนสูงสุด
        if spawn_timer <= 0 and len(saturns) + len(meteors) < MAX_EXTRAS:
            spawn_extra()
            spawn_timer = 0.12                   # ปล่อยทุก ๆ 0.12 วินาที
        if skill_time <= 0:                      # หมดเวลาสกิล
            end_skill()

    # ---- เคลื่อนที่นักบินด้วยปุ่มลูกศร ----
    if keyboard.left:
        player.x -= player_speed
    if keyboard.right:
        player.x += player_speed
    player.x = max(30, min(WIDTH - 30, player.x))   # จำกัดไม่ให้ออกนอกจอ

    # ==================== จัดการดาวเสาร์ทุกดวง ====================
    for s in saturns[:]:                         # วนในสำเนาลิสต์ ([:]) เพราะข้างในอาจลบสมาชิกออก
        if not skill_active:
            s.y += speed                         # ปกติ: ตกลงตามแรงโน้มถ่วง (ตอนสกิลหลุมดำดูดแทน)
        if s.colliderect(player):                # นักบินเก็บได้
            add_score(1)
            message = random.choice(praises)     # สุ่มคำชม
            message_timer = 60                   # โชว์ ~1 วินาที
            sounds.collect.play()
            if s.extra:
                saturns.remove(s)                # ดวงพิเศษ: ลบทิ้ง
            else:
                reset_saturn(s)                  # ดวงหลัก: ย้ายกลับไปบนสุดเพื่อใช้ใหม่
            if not skill_active:                 # สะสมพลังเฉพาะตอนที่สกิลยังไม่ทำงาน
                skill_charge += 1
                if skill_charge >= SKILL_NEED:   # พลังเต็ม = เปิดสกิล!
                    skill_charge = 0
                    skill_active = True
                    skill_time = SKILL_DURATION
                    spawn_timer = 0
                    swallowed = 0
                    message = "BLACK HOLE!"
                    message_timer = 90
                    sounds.blackhole.play()
        elif skill_active:                       # ตอนสกิลทำงาน หลุมดำดูดดาวเสาร์
            s.angle += 8                         # หมุนตัวตอนโดนดูด
            if pull_to_hole(s, 5) < 30:          # เข้าใกล้หลุมดำพอ = ถูกกลืน
                add_score(1)
                swallowed += 1
                explode(s.x, s.y, VOID, 12)      # ประกายสีม่วง
                play_suck()
                if s.extra:
                    saturns.remove(s)
                else:
                    reset_saturn(s)
        elif s.y > HEIGHT:                       # ตกพ้นขอบล่าง = เก็บไม่ทัน
            message = random.choice(taunts)      # สุ่มคำเยาะเย้ย
            message_timer = 60
            sounds.miss.play()
            reset_saturn(s)
            lose_life()                          # เสียชีวิต 1 ครั้ง
            if game_over:
                return

    # ==================== จัดการอุกกาบาตทุกก้อน ====================
    for m in meteors[:]:
        if skill_active:
            # ตอนสกิล: อุกกาบาตโดนดูด ไม่ทำอันตรายนักบิน
            m.angle += 10
            if pull_to_hole(m, 4) < 30:          # ถูกกลืน
                add_score(2)                     # ได้คะแนนมากกว่าดาวเสาร์
                swallowed += 1
                explode(m.x, m.y, VOID, 15)
                play_suck()
                if m.extra:
                    meteors.remove(m)
                else:
                    reset_meteor(m)
            continue                             # ข้ามส่วนล่างไปก้อนถัดไปเลย

        m.y += meteor_speed                      # ปกติ: ตกลงมาช้า ๆ
        m.angle += 2                             # หมุนตัวให้ดูสวย

        # หางไฟสีส้มตามหลังอุกกาบาต: สร้างอนุภาคเล็ก ๆ ทุกเฟรม
        particles.append([m.x + random.randint(-8, 8), m.y - 20,   # ตำแหน่งเหนืออุกกาบาตนิดหน่อย
                          random.uniform(-0.3, 0.3), -1,           # ลอยขึ้นเบา ๆ
                          random.randint(10, 18), (255, 140, 30)]) # อายุสั้น สีส้ม

        # เช็กชนนักบินด้วยระยะห่างจุดกึ่งกลาง (เล็กกว่ากรอบจริง ทำให้เล่นยุติธรรมขึ้น)
        if abs(m.x - player.x) < 40 and abs(m.y - player.y) < 55:
            explode(m.x, m.y, FIRE)              # ระเบิดสีไฟ
            sounds.hit.play()
            flash_timer = 15                     # ขอบจอแดงวาบ ~0.25 วินาที
            message = "Ouch!"
            message_timer = 40
            reset_meteor(m)                      # ส่งอุกกาบาตกลับไปด้านบน
            lose_life()
            if game_over:
                return
        elif m.y > HEIGHT + 60:                  # หลบพ้นแล้ว (ตกพ้นจอ)
            reset_meteor(m)                      # ปล่อยก้อนใหม่ ไม่เสียชีวิต


pgzrun.go()   # สั่งเริ่มเกม (วนเรียก update() และ draw() ต่อเนื่อง)