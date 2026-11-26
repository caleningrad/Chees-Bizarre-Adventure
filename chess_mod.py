
import pygame
import chess
import math
import sys
import os
import cv2
import numpy as np
import random

pygame.init()

try:
    pygame.mixer.init()
except pygame.error as error:
    print("Ошибка запуска аудио:", error)

# =========================
# НАСТРОЙКИ
# =========================

WIDTH, HEIGHT = 800, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("JOJO CHESS")

clock = pygame.time.Clock()

WHITE = (235, 225, 200)
BLACK = (65, 65, 75)
RED = (220, 35, 75)
DARK = (15, 12, 25)
PINK = (255, 70, 160)

font = pygame.font.SysFont("arial", 22)
small_font = pygame.font.SysFont("arial", 15)
big_font = pygame.font.SysFont("arial", 48, bold=True)
piece_font = pygame.font.SysFont("Segoe UI Symbol", 58)

BOARD_X = 20
BOARD_Y = 30
CELL = 80
BOARD_SIZE = CELL * 8

board = chess.Board()

selected = None
possible_moves = []

game_state = "chess"
animation_start = 0

# =========================
# СТЕНДЫ И СТРЕЛЫ
# =========================

STANDS = {
    chess.WHITE: None,
    chess.BLACK: None
}

# Каждый игрок получает свой стенд
# после нажатия собственной кнопки стрелы.

COOLDOWN_TIME = 60.0

cooldowns = {
    chess.WHITE: 0.0,
    chess.BLACK: 0.0
}

# King Crimson
extra_moves = 0
extra_owner = None

# The World
world_active = False
world_owner = None
world_end_time = 0

WORLD_DURATION = 1500  # 1,5 секунды

# =========================
# ПОИСК ФАЙЛОВ
# =========================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def find_folder(folder_name):
    possible_folders = [
        os.path.join(BASE_DIR, folder_name),
        os.path.join(os.path.dirname(BASE_DIR), folder_name),
        os.path.join(os.path.expanduser("~"), "Desktop", folder_name)
    ]

    for folder in possible_folders:
        if os.path.isdir(folder):
            return folder

    return None


def find_file(folder, filename):
    if not folder:
        return None

    for file in os.listdir(folder):
        if file.lower() == filename.lower():
            return os.path.join(folder, file)

    return None


# King Crimson
KC_DIR = find_folder("кинг кримзон")

video_path = find_file(
    KC_DIR,
    "кинг кримзон анимация.mp4"
)

kc_finish_audio_path = find_file(
    KC_DIR,
    "кинг кримзон звук.mp3"
)

kc_start_audio_path = find_file(
    KC_DIR,
    "кинг кримзон звук для начало.mp3"
)

# The World
WORLD_DIR = find_folder("За Вардо")

world_eat_audio_path = find_file(
    WORLD_DIR,
    "звук поедание фигуры или пешки.mp3"
)

world_start_audio_path = find_file(
    WORLD_DIR,
    "звук за вардо начало.mp3"
)

world_finish_audio_path = find_file(
    WORLD_DIR,
    "врема сново возобновило свой ход.mp3"
)
# Killer Queen
KQ_DIR = find_folder("килер квин")

print("\nKing Crimson:")
print("Папка:", KC_DIR)
print("Видео:", video_path)
print("Начальный звук:", kc_start_audio_path)
print("Финальный звук:", kc_finish_audio_path)

print("\nThe World:")
print("Папка:", WORLD_DIR)
print("Звук активации:", world_start_audio_path)
print("Звук взятия:", world_eat_audio_path)
print("Звук окончания:", world_finish_audio_path)

# =========================
# ЗАГРУЗКА ЗВУКОВ THE WORLD
# =========================

def load_sound(path, name):
    if not pygame.mixer.get_init():
        return None

    if not path:
        print("Не найден звук:", name)
        return None

    try:
        sound = pygame.mixer.Sound(path)
        print("Загружен звук:", name)
        return sound
    except pygame.error as error:
        print("Ошибка загрузки звука", name, ":", error)
        return None


world_eat_sound = load_sound(
    world_eat_audio_path,
    "поедание фигуры"
)

world_start_sound = load_sound(
    world_start_audio_path,
    "активация The World"
)

world_finish_sound = load_sound(
    world_finish_audio_path,
    "возобновление времени"
)


def play_sound(sound):
    if sound and pygame.mixer.get_init():
        sound.play()


# =========================
# АУДИО KING CRIMSON
# =========================

def play_kc_start_audio():
    if not pygame.mixer.get_init():
        return

    if kc_start_audio_path:
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(kc_start_audio_path)
            pygame.mixer.music.play()
        except pygame.error as error:
            print("Ошибка начального звука KC:", error)


def play_kc_finish_audio():
    if not pygame.mixer.get_init():
        return

    if kc_finish_audio_path:
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(kc_finish_audio_path)
            pygame.mixer.music.play()
        except pygame.error as error:
            print("Ошибка финального звука KC:", error)


# =========================
# ВИДЕО KING CRIMSON
# =========================

video_capture = None
video_fps = 30
video_delay = 1 / 30
video_timer = 0
video_frame = None


def start_video():
    global video_capture
    global video_fps, video_delay
    global video_timer, video_frame
    global game_state

    game_state = "stand_video"

    video_timer = 0
    video_frame = None

    play_kc_finish_audio()

    if not video_path:
        print("Видео King Crimson не найдено.")
        stop_video()
        return

    video_capture = cv2.VideoCapture(video_path)

    if not video_capture.isOpened():
        print("Не удалось открыть видео.")
        video_capture.release()
        video_capture = None
        stop_video()
        return

    fps = video_capture.get(cv2.CAP_PROP_FPS)

    video_fps = min(fps, 60) if fps > 0 else 30
    video_delay = 1 / video_fps

    print("Видео King Crimson запущено.")


def stop_video():
    global video_capture, video_frame
    global game_state

    if video_capture is not None:
        video_capture.release()
        video_capture = None

    video_frame = None
    game_state = "chess"

    print("Видео King Crimson завершено.")


def draw_video():
    global video_frame, video_timer

    screen.fill((15, 5, 20))

    if video_capture is None:
        stop_video()
        return

    video_timer += clock.get_time() / 1000

    while video_timer >= video_delay:
        video_timer -= video_delay

        success, frame = video_capture.read()

        if not success:
            stop_video()
            return

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower_green = np.array([35, 45, 35])
        upper_green = np.array([90, 255, 255])

        mask = cv2.inRange(
            hsv,
            lower_green,
            upper_green
        )

        mask = cv2.GaussianBlur(mask, (5, 5), 0)

        alpha = 255 - mask

        rgba = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGBA
        )

        rgba[:, :, 3] = alpha

        h, w = rgba.shape[:2]

        video_frame = pygame.image.frombuffer(
            rgba.tobytes(),
            (w, h),
            "RGBA"
        ).copy()

        break

    if video_frame is not None:
        scaled = pygame.transform.smoothscale(
            video_frame,
            (WIDTH, HEIGHT)
        )

        screen.blit(scaled, (0, 0))


# =========================
# ТЕКСТ И КНОПКИ
# =========================

def draw_text(text, font_obj, color, x, y, center=True):
    image = font_obj.render(str(text), True, color)
    rect = image.get_rect()

    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)

    screen.blit(image, rect)


def draw_button(text, rect, color=(130, 35, 65)):
    rect = pygame.Rect(rect)

    pygame.draw.rect(
        screen,
        color,
        rect,
        border_radius=10
    )

    pygame.draw.rect(
        screen,
        WHITE,
        rect,
        2,
        border_radius=10
    )

    draw_text(
        text,
        small_font,
        WHITE,
        rect.centerx,
        rect.centery
    )


# =========================
# СВЕЧЕНИЕ
# =========================

def draw_glow(x, y, radius, power=1):
    glow = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    for i in range(15, 0, -1):
        r = int(radius * i / 15)
        alpha = int(5 * power * (16 - i))

        pygame.draw.circle(
            glow,
            (230, 25, 75, min(alpha, 90)),
            (x, y),
            r
        )

    screen.blit(glow, (0, 0))


# =========================
# ПОЛУЧЕНИЕ СТЕНДА
# =========================

def use_arrow(player):
    if STANDS[player] is not None:
        return

    roll = random.random()

    if roll < 0.12:
        stand = "King Crimson"
    elif roll < 0.24:
        stand = "The World"
    else:
        stand = None

    STANDS[player] = stand

    player_name = "Белые" if player else "Чёрные"

    if stand:
        print(player_name, "получили стенд:", stand)
    else:
        print(player_name, "не получили стенд. Стрела осталась.")


# =========================
# KING CRIMSON
# =========================

def activate_king_crimson():
    global game_state, animation_start
    global extra_moves, extra_owner
    global selected, possible_moves

    player = board.turn

    if board.is_game_over():
        return

    if STANDS[player] != "King Crimson":
        return

    if cooldowns[player] > 0:
        return

    if extra_moves > 0 or world_active:
        return

    cooldowns[player] = COOLDOWN_TIME

    extra_moves = 2
    extra_owner = player

    selected = None
    possible_moves = []

    play_kc_start_audio()

    animation_start = pygame.time.get_ticks()
    game_state = "pink_flash"

    print("KING CRIMSON АКТИВИРОВАН!")


def draw_pink_overlay():
    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    overlay.fill((255, 50, 150, 95))
    screen.blit(overlay, (0, 0))

    draw_text(
        "KING CRIMSON",
        font,
        WHITE,
        400,
        15
    )


def draw_pink_flash():
    screen.fill(PINK)

    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    overlay.fill((255, 50, 150, 150))
    screen.blit(overlay, (0, 0))

    draw_text(
        "KING CRIMSON",
        big_font,
        WHITE,
        400,
        350
    )


# =========================
# THE WORLD
# =========================

def activate_the_world():
    global world_active, world_owner
    global world_end_time
    global selected, possible_moves
    global cooldowns

    player = board.turn

    if board.is_game_over():
        return

    if STANDS[player] != "The World":
        return

    if cooldowns[player] > 0:
        return

    if extra_moves > 0 or world_active:
        return

    cooldowns[player] = COOLDOWN_TIME

    world_active = True
    world_owner = player

    world_end_time = (
        pygame.time.get_ticks() + WORLD_DURATION
    )

    selected = None
    possible_moves = []

    play_sound(world_start_sound)

    print("ZA WARUDO! ВРЕМЯ ОСТАНОВЛЕНО!")


def finish_the_world():
    global world_active, world_owner
    global selected, possible_moves

    if not world_active:
        return

    owner = world_owner

    world_active = False
    world_owner = None

    # После остановки времени ход переходит сопернику.
    board.turn = not owner

    selected = None
    possible_moves = []

    play_sound(world_finish_sound)

    print("ВРЕМЯ СНОВА ИДЁТ!")


def draw_world_overlay():
    # Полупрозрачный серый слой поверх всей игры.
    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    overlay.fill((130, 130, 130, 145))
    screen.blit(overlay, (0, 0))

    draw_text(
        "ZA WARUDO!",
        big_font,
        WHITE,
        400,
        350
    )


# =========================
# ШАХМАТНЫЕ ФИГУРЫ
# =========================

def get_piece_symbol(piece):
    symbols = {
        "K": "♔", "Q": "♕", "R": "♖",
        "B": "♗", "N": "♘", "P": "♙",
        "k": "♚", "q": "♛", "r": "♜",
        "b": "♝", "n": "♞", "p": "♟"
    }

    return symbols[piece.symbol()]


# =========================
# ПРАВАЯ ПАНЕЛЬ
# =========================

ARROW_WHITE_RECT = pygame.Rect(682, 330, 111, 42)
ARROW_BLACK_RECT = pygame.Rect(682, 385, 111, 42)

ABILITY_RECT = pygame.Rect(682, 475, 111, 45)


def draw_player_arrow(player, rect):
    name = "БЕЛЫЕ" if player == chess.WHITE else "ЧЁРНЫЕ"

    draw_text(
        name,
        small_font,
        WHITE,
        rect.centerx,
        rect.y - 13
    )

    if STANDS[player] is None:
        draw_button(
            "ИСП. СТРЕЛУ",
            rect,
            (100, 65, 130)
        )
    else:
        draw_text(
            STANDS[player],
            small_font,
            (255, 200, 100),
            rect.centerx,
            rect.centery
        )

        pygame.draw.rect(
            screen,
            (100, 65, 130),
            rect,
            2,
            border_radius=10
        )


def draw_ability_panel():
    player = board.turn
    stand = STANDS[player]

    if stand is None:
        return

    cooldown = cooldowns[player]

    if cooldown > 0:
        draw_text(
            "ПЕРЕЗАРЯДКА",
            small_font,
            (255, 130, 160),
            737,
            445
        )

        draw_text(
            str(math.ceil(cooldown)) + " сек.",
            font,
            RED,
            737,
            465
        )

        return

    if extra_moves > 0 or world_active:
        return

    if board.is_game_over():
        return

    if stand == "King Crimson":
        draw_button(
            "АКТИВИРОВАТЬ",
            ABILITY_RECT
        )

    elif stand == "The World":
        draw_button(
            "ZA WARUDO!",
            ABILITY_RECT,
            (90, 90, 100)
        )


# =========================
# ШАХМАТНАЯ ДОСКА
# =========================

def draw_board():
    screen.fill((25, 22, 32))

    for row in range(8):
        for col in range(8):
            x = BOARD_X + col * CELL
            y = BOARD_Y + row * CELL

            color = WHITE if (row + col) % 2 == 0 else BLACK

            pygame.draw.rect(
                screen,
                color,
                (x, y, CELL, CELL)
            )

    # Возможные ходы
    for move in possible_moves:
        col = chess.square_file(move.to_square)
        row = 7 - chess.square_rank(move.to_square)

        pygame.draw.circle(
            screen,
            (80, 180, 100),
            (
                BOARD_X + col * CELL + CELL // 2,
                BOARD_Y + row * CELL + CELL // 2
            ),
            12
        )

    # Выбранная фигура
    if selected is not None:
        col = chess.square_file(selected)
        row = 7 - chess.square_rank(selected)

        pygame.draw.rect(
            screen,
            (230, 210, 50),
            (
                BOARD_X + col * CELL,
                BOARD_Y + row * CELL,
                CELL,
                CELL
            ),
            4
        )

    # Фигуры
    for square in chess.SQUARES:
        piece = board.piece_at(square)

        if piece:
            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            x = BOARD_X + col * CELL + CELL // 2
            y = BOARD_Y + row * CELL + CELL // 2

            color = (
                (20, 20, 20)
                if piece.color
                else (255, 255, 255)
            )

            draw_text(
                get_piece_symbol(piece),
                piece_font,
                color,
                x,
                y
            )

    # Правая панель
    pygame.draw.rect(
        screen,
        (35, 30, 45),
        (675, 0, 125, HEIGHT)
    )

    draw_text("JOJO", font, RED, 737, 45)
    draw_text("CHESS", font, WHITE, 737, 75)

    if board.is_checkmate():
        status = "МАТ!"
    elif board.is_stalemate():
        status = "ПАТ"
    elif board.is_insufficient_material():
        status = "НИЧЬЯ"
    elif board.is_check():
        status = "ШАХ!"
    else:
        status = "Ход белых" if board.turn else "Ход чёрных"

    draw_text(
        status,
        small_font,
        WHITE,
        737,
        145
    )

    # Кнопки стрел
    draw_player_arrow(
        chess.WHITE,
        ARROW_WHITE_RECT
    )

    draw_player_arrow(
        chess.BLACK,
        ARROW_BLACK_RECT
    )

    # Стенд текущего игрока
    current_stand = STANDS[board.turn]

    draw_text(
        "ТЕКУЩИЙ СТЕНД",
        small_font,
        WHITE,
        737,
        420
    )

    if current_stand:
        draw_text(
            current_stand,
            small_font,
            (255, 200, 100),
            737,
            440
        )

    draw_ability_panel()

    if extra_moves > 0:
        draw_text(
            "БОНУСНЫЕ",
            small_font,
            (255, 100, 130),
            737,
            550
        )

        draw_text(
            "ХОДЫ: " + str(extra_moves),
            small_font,
            RED,
            737,
            575
        )

    if world_active:
        draw_text(
            "ВРЕМЯ СТОИТ",
            small_font,
            WHITE,
            737,
            550
        )

    draw_text(
        "R - рестарт",
        small_font,
        WHITE,
        737,
        650
    )

    if extra_moves > 0:
        draw_pink_overlay()


# =========================
# ОБРАБОТКА ХОДОВ
# =========================

def handle_board_click(pos):
    global selected, possible_moves
    global extra_moves, extra_owner
    global world_active, world_owner

    if board.is_game_over():
        return

    x, y = pos

    if not (
        BOARD_X <= x < BOARD_X + BOARD_SIZE
        and BOARD_Y <= y < BOARD_Y + BOARD_SIZE
    ):
        return

    col = (x - BOARD_X) // CELL
    row = (y - BOARD_Y) // CELL

    square = chess.square(col, 7 - row)

    if selected is None:
        piece = board.piece_at(square)

        if piece and piece.color == board.turn:
            selected = square

            possible_moves = [
                move for move in board.legal_moves
                if move.from_square == square
            ]

    else:
        move = chess.Move(selected, square)
        piece = board.piece_at(selected)

        if piece and piece.piece_type == chess.PAWN:
            if chess.square_rank(square) in (0, 7):
                move = chess.Move(
                    selected,
                    square,
                    promotion=chess.QUEEN
                )

        if move in board.legal_moves:
            moving_color = board.turn

            # Проверяем, было ли взятие.
            was_capture = board.is_capture(move)

            board.push(move)

            # Звук взятия во время остановки времени.
            if world_active and was_capture:
                play_sound(world_eat_sound)

            if board.is_game_over():
                extra_moves = 0
                extra_owner = None

                if world_active:
                    world_active = False
                    world_owner = None

                if pygame.mixer.get_init():
                    pygame.mixer.music.stop()

            elif world_active and world_owner == moving_color:
                # Во время остановки времени
                # игрок сохраняет очередь.
                board.turn = moving_color

            elif extra_moves > 0 and extra_owner == moving_color:
                extra_moves -= 1

                if extra_moves > 0:
                    board.turn = moving_color

                else:
                    extra_owner = None
                    start_video()

        selected = None
        possible_moves = []


# =========================
# СБРОС ПАРТИИ
# =========================

def reset_game():
    global board, selected, possible_moves
    global extra_moves, extra_owner
    global world_active, world_owner
    global cooldowns, STANDS
    global game_state

    board.reset()

    selected = None
    possible_moves = []

    extra_moves = 0
    extra_owner = None

    world_active = False
    world_owner = None

    cooldowns = {
        chess.WHITE: 0.0,
        chess.BLACK: 0.0
    }

    STANDS = {
        chess.WHITE: None,
        chess.BLACK: None
    }

    game_state = "chess"

    if pygame.mixer.get_init():
        pygame.mixer.music.stop()

    print("Партия сброшена.")


# =========================
# ГЛАВНЫЙ ЦИКЛ
# =========================

running = True

while running:

    dt = clock.tick(60) / 1000
    now = pygame.time.get_ticks()

    # Перезарядка идёт только во время хода
    # соответствующего игрока.
    if game_state == "chess":
        if cooldowns[board.turn] > 0:
            cooldowns[board.turn] -= dt
            cooldowns[board.turn] = max(
                0,
                cooldowns[board.turn]
            )

    # Проверка окончания остановки времени.
    if world_active and now >= world_end_time:
        finish_the_world()

    mouse_pos = pygame.mouse.get_pos()

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_r and game_state == "chess":
                reset_game()

        if event.type == pygame.MOUSEBUTTONDOWN:

            if event.button == 1 and game_state == "chess":

                # Стрела белых
                if ARROW_WHITE_RECT.collidepoint(mouse_pos):
                    use_arrow(chess.WHITE)

                # Стрела чёрных
                elif ARROW_BLACK_RECT.collidepoint(mouse_pos):
                    use_arrow(chess.BLACK)

                # Способность текущего игрока
                elif ABILITY_RECT.collidepoint(mouse_pos):

                    if STANDS[board.turn] == "King Crimson":
                        activate_king_crimson()

                    elif STANDS[board.turn] == "The World":
                        activate_the_world()

                else:
                    # Во время остановки времени
                    # ходить может только её владелец.
                    if world_active:
                        if board.turn == world_owner:
                            handle_board_click(mouse_pos)
                    else:
                        handle_board_click(mouse_pos)

    # =========================
    # ОТРИСОВКА
    # =========================

    if game_state == "pink_flash":
        draw_pink_flash()

        if pygame.time.get_ticks() - animation_start >= 350:
            game_state = "chess"

    elif game_state == "stand_video":
        draw_video()

    else:
        draw_board()

        if world_active:
            draw_world_overlay()

    pygame.display.flip()


# =========================
# ЗАВЕРШЕНИЕ
# =========================

if video_capture is not None:
    video_capture.release()

if pygame.mixer.get_init():
    pygame.mixer.music.stop()

pygame.quit()
sys.exit()
