import pygame
import random
import sqlite3
import sys

# Инициализация PyGame
pygame.init()

# Настройки экрана
WIDTH, HEIGHT = 500, 400
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Hit & Roll")

# Настройка базы данных
conn = sqlite3.connect('game.db')
cursor = conn.cursor()

# Создаем таблицу, если ее еще нет: храним имя игрока, его рекорд и цвет мяча
cursor.execute('''
               CREATE TABLE IF NOT EXISTS highscores (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               player_name TEXT NOT NULL,
               score INTEGER NOT NULL,
               color TEXT DEFAULT "red"
               )
        ''')
# Сохраняем изменения в базе данных
conn.commit()

# Цвета
BACKGROUND = (7, 59, 76)
WHITE      = (255, 255, 255)
YELLOW     = (255, 209, 102)
RED        = (239, 71, 111)
GREEN      = (6, 214, 160)
GRAY       = (150, 150, 150)
PURPLE     = (180, 60, 255)
BLUE       = (60, 120, 255)

# Отображаем строки цветовых имён в значениях RGB
# Это позволяет хранить "красный", "синий" и т.д. в базе данных и посмотреть цвет позже
BALL_COLORS = {
    "red":    RED,
    "blue":   BLUE,
    "green":  GREEN,
    "purple": PURPLE,
}

BALL_COLOR_NAMES = list(BALL_COLORS.keys())

# Настройки мяча
ball_radius = 10
ball_color  = BALL_COLORS["red"]
ball_color_index = 0

# Стартовое положение мяча по центру экрана
ball_x, ball_y = WIDTH // 2, HEIGHT // 2

# Случайное горизонтальное направление в начале, всегда движущееся вверх
ball_speed_x = random.choice([-3, -2, -1, 1, 2, 3])
ball_speed_y = -3

# Переменные игрока
current_player       = ""
player_name_input    = ""
previous_highscore   = 0
new_record_timer     = 0
hit_count            = 0

# Настройки платформы
platform_width, platform_height = 100, 10
platform_x = WIDTH  // 2 - platform_width // 2
platform_y = HEIGHT - 30
platform_speed = 5

# Часы для управления частотой кадров цикла игры
clock = pygame.time.Clock()
FPS   = 60

score = 0

# Два размера шрифта для рендеринга текста на экране
font       = pygame.font.SysFont('Arial', 24)
font_small = pygame.font.SysFont('Arial', 18)


def load_players():
    """Load all players from the database, sorted by highest score first."""
    cursor.execute('SELECT player_name, score, color FROM highscores ORDER BY score DESC')
    return cursor.fetchall()  # Возвращает список (имя, оценка, цвет)


def save_score(conn, cursor, player_name, score, color):
    """
    Save or update a player's score in the database.
    - If the player already exists, only update if the new score is higher.
    - If the player is new, insert a fresh row.
    """
    # Проверьте, есть ли этот плеер в базе данных
    cursor.execute('SELECT score FROM highscores WHERE player_name = ?', (player_name,))
    result = cursor.fetchone()

    # Если игрок существует, сравните высокий балл с новым
    if result:
        old_score = result[0]
        if score > old_score:
            # Если новая оценка выше, обновите как оценку, так и цвет
            cursor.execute(
                'UPDATE highscores SET score = ?, color = ? WHERE player_name = ?',
                (score, color, player_name)
            )
        else:
            # Если новый балл не выше, только обновите цвет
            cursor.execute(
                'UPDATE highscores SET color = ? WHERE player_name = ?',
                (color, player_name)
            )
    else:
        # Если игрок не существует, вставьте новую строку с его именем, счетом и цветом
        cursor.execute(
            'INSERT INTO highscores (player_name, score, color) VALUES (?, ?, ?)',
            (player_name, score, color)
        )

    conn.commit()


def reset_game():
    """
    Reset all game variables back to their starting values.
    Called when the player starts a new game after game over or a new record.
    Uses 'global' to modify variables defined outside this function.
    """
    global score, ball_x, ball_y, ball_speed_x, ball_speed_y, platform_x
    global existing_players, select_options, selected_index, hit_count

    score     = 0
    hit_count = 0

    # Поместите мяч обратно в центр со свежим случайным направлением
    ball_x, ball_y = WIDTH // 2, HEIGHT // 2
    ball_speed_x   = random.choice([-3, -2, -1, 1, 2, 3])
    ball_speed_y   = -3

    # Перецентрируй платформу
    platform_x = WIDTH // 2 - platform_width // 2

    # Перезагрузите список игроков из базы данных, если он изменился
    existing_players = load_players()
    select_options   = [row[0] for row in existing_players] + ["Новый игрок"]
    selected_index   = 0


# Загружайте существующих игроков один раз при запуске, чтобы мы могли показать экран выбора имени
existing_players = load_players()
# Создайте список опций: все существующие имена игроков + «Новый игрок» в конце
select_options   = [row[0] for row in existing_players] + ["Новый игрок"]
selected_index   = 0      # Which player is highlighted on the name selection screen
color_select_index = 0    # Which color is highlighted on the ball color screen

# Если есть существующие игроки, покажите экран выбора. В противном случае перейдите прямо к вводу имени для нового игрока
state = "name_select" if existing_players else "name_input"

# 'running' определяет, будет ли цикл продолжен
running = True
while running:

    # pygame.event.get() возвращает все входные данные событиеs с последнего кадра
    for event in pygame.event.get():

        # Пользователь нажал кнопку X, чтобы закрыть окно
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            # Обработка нажатий клавиш в зависимости от текущего состояния игры
            if state in ("new_record", "game_over"):
                reset_game()
                state = "name_select" if existing_players else "name_input"

            # Экран выбора имени: перейдите по списку игроков или выберите создание нового
            elif state == "name_select":
                if event.key == pygame.K_UP:
                    if selected_index > 0:
                        selected_index -= 1
                elif event.key == pygame.K_DOWN:
                    if selected_index < len(select_options) - 1:
                        selected_index += 1
                elif event.key == pygame.K_RETURN:
                    if select_options[selected_index] == "Новый игрок":
                        # Игрок решил создать новое имя, поэтому очистите ввод и перейдите на экран ввода имени
                        state = "name_input"
                    else:
                        # Выбран существующий игрок, так что загрузите их высокий счет и предпочитаемый цвет мяча
                        current_player     = select_options[selected_index]
                        previous_highscore = existing_players[selected_index][1]
                        saved_color        = existing_players[selected_index][2]

                        # Восстановить предпочитаемый цвет мяча
                        ball_color_index = BALL_COLOR_NAMES.index(saved_color)
                        ball_color = BALL_COLORS[BALL_COLOR_NAMES[ball_color_index]]

                        state = "playing"

            # Экран выбора цвета мяча
            elif state == "color_select":
                if event.key == pygame.K_LEFT:
                    if color_select_index > 0:
                        color_select_index -= 1
                elif event.key == pygame.K_RIGHT:
                    if color_select_index < 3:
                        color_select_index += 1
                elif event.key == pygame.K_RETURN:
                    # Подтвердите выбранный цвет и начните играть
                    ball_color_index = color_select_index
                    ball_color       = BALL_COLORS[BALL_COLOR_NAMES[ball_color_index]]
                    state = "playing"

            # Название экрана ввода
            elif state == "name_input":
                if event.key == pygame.K_BACKSPACE:
                    player_name_input = player_name_input[:-1]
                elif event.key == pygame.K_RETURN and player_name_input:
                    current_player     = player_name_input
                    player_name_input  = ""
                    color_select_index = 0
                    state = "color_select"
                else:
                    player_name_input += event.unicode

    # Обработка состояния игры: отрисовка соответствующего экрана на основе текущего состояния
    if state == "name_select":
        screen.fill(BACKGROUND)
        title = font.render("Кто играет?", True, WHITE)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 60))

        for i, option in enumerate(select_options):
            color = YELLOW if i == selected_index else WHITE
            if option == "Новый игрок":
                text = option
            else:
                highscore = existing_players[i][1]
                text = f"{option} ({highscore})"
            label = font.render(text, True, color)
            screen.blit(label, (WIDTH // 2 - label.get_width() // 2, 130 + i * 36))

        pygame.display.flip()

    elif state == "name_input":
        screen.fill(BACKGROUND)
        title     = font.render("Введите ваше имя:", True, WHITE)
        name_text = font.render(player_name_input + "|", True, GREEN)
        screen.blit(title,     (WIDTH // 2 - title.get_width()     // 2, HEIGHT // 2 - 40))
        screen.blit(name_text, (WIDTH // 2 - name_text.get_width() // 2, HEIGHT // 2))
        pygame.display.flip()

    elif state == "color_select":
        screen.fill(BACKGROUND)
        title = font.render("Выбери цвет мяча:", True, WHITE)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 80))

        spacing = 80
        total   = len(BALL_COLOR_NAMES)
        start_x = WIDTH // 2 - (total * spacing) // 2 + spacing // 2
        cy      = HEIGHT // 2

        for i, name in enumerate(BALL_COLOR_NAMES):
            cx = start_x + i * spacing
            c  = BALL_COLORS[name]
            radius = ball_radius + 14 if i == color_select_index else ball_radius + 10
            pygame.draw.circle(screen, c, (cx, cy), radius)

        pygame.display.flip()

    elif state == "playing":
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]  and platform_x > 0:
            platform_x -= platform_speed
        if keys[pygame.K_RIGHT] and platform_x < WIDTH - platform_width:
            platform_x += platform_speed

        ball_x += ball_speed_x
        ball_y += ball_speed_y

        if ball_x <= ball_radius or ball_x >= WIDTH - ball_radius:
            ball_speed_x *= -1
        if ball_y <= ball_radius:
            ball_speed_y *= -1

        if (ball_y + ball_radius >= platform_y and
            ball_y - ball_radius <= platform_y + platform_height and
            ball_x >= platform_x and
            ball_x <= platform_x + platform_width):

            hit_count += 1

            if hit_count % 2 == 0:
                ball_speed_x *= 1.06
                ball_speed_y  = -abs(ball_speed_y) * 1.06
            else:
                ball_speed_y = -abs(ball_speed_y)

            ball_y = platform_y - ball_radius - 1
            score += 1

        if ball_y >= HEIGHT:
            save_score(conn, cursor, current_player, score, BALL_COLOR_NAMES[ball_color_index])
            if score > previous_highscore:
                new_record_timer = pygame.time.get_ticks()
                state = "new_record"
            else:
                state = "game_over"

        screen.fill(BACKGROUND)
        score_text = font.render(f"Счет: {score}  Игрок: {current_player}", True, WHITE)
        screen.blit(score_text, (10, 10))
        pygame.draw.circle(screen, ball_color, (ball_x, ball_y), ball_radius)
        pygame.draw.rect(screen, GREEN, (platform_x, platform_y, platform_width, platform_height))
        pygame.display.flip()

    elif state == "game_over":
        screen.fill(BACKGROUND)
        line1 = font.render("Игра окончена!", True, RED)
        line2 = font.render(f"Счет: {score}",  True, WHITE)
        screen.blit(line1, (WIDTH // 2 - line1.get_width() // 2, HEIGHT // 2 - 40))
        screen.blit(line2, (WIDTH // 2 - line2.get_width() // 2, HEIGHT // 2 + 10))
        pygame.display.flip()

    elif state == "new_record":
        elapsed = pygame.time.get_ticks() - new_record_timer
        flash   = (elapsed // 300) % 2 == 0

        screen.fill(BACKGROUND)
        color = YELLOW if flash else WHITE
        line1 = font.render("НОВЫЙ РЕКОРД!", True, color)
        line2 = font.render(f"{current_player}: {score}", True, WHITE)
        screen.blit(line1, (WIDTH // 2 - line1.get_width() // 2, HEIGHT // 2 - 40))
        screen.blit(line2, (WIDTH // 2 - line2.get_width() // 2, HEIGHT // 2 + 10))
        pygame.display.flip()

    clock.tick(FPS)

# Правильно закройте соединение с базой данных при выходе из игры
conn.close()
pygame.quit()