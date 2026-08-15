import chess_engine
import ai_engine
import pygame as py
import sys
import threading
from enums import Player
from PIL import Image

py.init()

infoObject = py.display.Info()
# Start with a standard window size instead of full screen
WIDTH, HEIGHT = int(infoObject.current_w * 0.8), int(infoObject.current_h * 0.8)
SCREEN = py.display.set_mode((WIDTH, HEIGHT), py.RESIZABLE)
py.display.set_caption("Chess AI - Premium")

# Configuration
DEFAULT_TIME = 10 * 60
AI_DEPTH = 3

# Global Geometry
BOARD_SIZE = 0
DIMENSION = 8
SQ_SIZE = 0
BOARD_X = 0
BOARD_Y = 0

MAX_FPS = 30
IMAGES = {}
COLORS = [py.Color("#EEEED2"), py.Color("#769656")]

def load_image(path):
    try:
        return py.image.load(path)
    except py.error:
        pil_image = Image.open(path)
        if pil_image.mode != "RGBA":
            pil_image = pil_image.convert("RGBA")
        return py.image.frombytes(pil_image.tobytes(), pil_image.size, "RGBA")

def load_images():
    if SQ_SIZE <= 0: return
    for p in Player.PIECES:
        img = load_image("images/" + p + ".png")
        IMAGES[p] = py.transform.smoothscale(img, (SQ_SIZE, SQ_SIZE))

def update_geometry():
    global BOARD_SIZE, SQ_SIZE, BOARD_X, BOARD_Y
    # Set sidebar width
    sidebar_width = 250
    # Calculate available space
    available_width = WIDTH - sidebar_width - 60 # padding
    BOARD_SIZE = int(min(available_width, HEIGHT * 0.85))
    
    # Ensure divisible by 8
    BOARD_SIZE = (BOARD_SIZE // 8) * 8
    SQ_SIZE = BOARD_SIZE // 8
    
    # Center the combined block (board + sidebar)
    total_w = BOARD_SIZE + 20 + sidebar_width
    BOARD_X = max(10, (WIDTH - total_w) // 2)
    BOARD_Y = max(10, (HEIGHT - BOARD_SIZE) // 2)
    load_images()

update_geometry()

def get_font(size, bold=False):
    # Pygame accepts a comma-separated string for font fallback
    font_name = "helvetica,arial,sans-serif"
    return py.font.SysFont(font_name, size, bold=bold)

class ModernButton:
    def __init__(self, x, y, width, height, text, font_size=30, base_color="#333333", hover_color="#555555"):
        self.rect = py.Rect(x, y, width, height)
        self.text_input = text
        self.font = get_font(font_size, True)
        self.base_color = py.Color(base_color)
        self.hover_color = py.Color(hover_color)
        self.current_color = self.base_color
        self.text_surface = self.font.render(self.text_input, True, py.Color("white"))
        self.text_rect = self.text_surface.get_rect(center=self.rect.center)

    def update_position(self, x, y, width, height):
        self.rect = py.Rect(x, y, width, height)
        self.text_rect = self.text_surface.get_rect(center=self.rect.center)

    def draw(self, screen):
        py.draw.rect(screen, self.current_color, self.rect, border_radius=12)
        screen.blit(self.text_surface, self.text_rect)

    def check_hover(self, position):
        if self.rect.collidepoint(position):
            self.current_color = self.hover_color
            return True
        else:
            self.current_color = self.base_color
            return False

    def is_clicked(self, position, event):
        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(position):
                return True
        return False

def format_time(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def draw_text(screen, text, y_offset=0):
    font = get_font(50, True)
    text_object = font.render(text, True, py.Color("White"))
    shadow_object = font.render(text, True, py.Color("Black"))
    text_location = py.Rect(0, 0, WIDTH, HEIGHT).move(WIDTH / 2 - text_object.get_width() / 2,
                                                      HEIGHT / 2 - text_object.get_height() / 2 + y_offset)
    screen.blit(shadow_object, text_location.move(2, 2))
    screen.blit(text_object, text_location)

def draw_squares(screen):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            color = COLORS[(r + c) % 2]
            rect = py.Rect(BOARD_X + c * SQ_SIZE, BOARD_Y + r * SQ_SIZE, SQ_SIZE, SQ_SIZE)
            py.draw.rect(screen, color, rect)

def draw_coordinates(screen):
    font = get_font(max(12, int(SQ_SIZE*0.15)), True)
    for i in range(DIMENSION):
        text = font.render(chr(97 + i), True, py.Color("gray"))
        screen.blit(text, (BOARD_X + i * SQ_SIZE + SQ_SIZE - text.get_width() - 2, BOARD_Y + BOARD_SIZE - text.get_height() - 2))
        text = font.render(str(8 - i), True, py.Color("gray"))
        screen.blit(text, (BOARD_X + 2, BOARD_Y + i * SQ_SIZE + 2))

def draw_pieces(screen, game_state):
    for r in range(DIMENSION):
        for c in range(DIMENSION):
            piece = game_state.get_piece(r, c)
            if piece is not None and piece != Player.EMPTY:
                rect = py.Rect(BOARD_X + c * SQ_SIZE, BOARD_Y + r * SQ_SIZE, SQ_SIZE, SQ_SIZE)
                screen.blit(IMAGES[piece.get_player() + "_" + piece.get_name()], rect)

def highlight_square(screen, game_state, valid_moves, square_selected):
    if square_selected != () and game_state.is_valid_piece(square_selected[0], square_selected[1]):
        row, col = square_selected
        if (game_state.whose_turn() and game_state.get_piece(row, col).is_player(Player.PLAYER_1)) or            (not game_state.whose_turn() and game_state.get_piece(row, col).is_player(Player.PLAYER_2)):
            s = py.Surface((SQ_SIZE, SQ_SIZE))
            s.set_alpha(100)
            s.fill(py.Color("blue"))
            screen.blit(s, (BOARD_X + col * SQ_SIZE, BOARD_Y + row * SQ_SIZE))
            s.fill(py.Color("yellow"))
            for move in valid_moves:
                screen.blit(s, (BOARD_X + move[1] * SQ_SIZE, BOARD_Y + move[0] * SQ_SIZE))

def get_chess_notation(move):
    letters = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
    try:
        start = letters[move.starting_square_col] + str(8 - move.starting_square_row)
        end = letters[move.ending_square_col] + str(8 - move.ending_square_row)
        return start + "-" + end
    except:
        return "??"

def draw_timers_and_sidebar(screen, game_state, white_time, black_time, resign_btn, draw_btn, quit_btn):
    # Sidebar dimensions
    sidebar_x = BOARD_X + BOARD_SIZE + 20
    sidebar_w = 250 # Fixed width for clean look
    
    # 1. Black Timer (Top)
    font = get_font(35, True)
    is_white_turn = game_state.whose_turn()
    black_color = py.Color("white") if not is_white_turn else py.Color("gray")
    b_text = font.render(format_time(black_time), True, black_color)
    b_bg = py.Rect(sidebar_x, BOARD_Y, sidebar_w, 50)
    py.draw.rect(screen, py.Color("#333333"), b_bg, border_radius=8)
    screen.blit(b_text, b_text.get_rect(center=b_bg.center))
    
    # 2. White Timer (Bottom)
    white_color = py.Color("white") if is_white_turn else py.Color("gray")
    w_text = font.render(format_time(white_time), True, white_color)
    w_bg = py.Rect(sidebar_x, BOARD_Y + BOARD_SIZE - 50, sidebar_w, 50)
    py.draw.rect(screen, py.Color("#333333"), w_bg, border_radius=8)
    screen.blit(w_text, w_text.get_rect(center=w_bg.center))
    
    # 3. Move History (Middle)
    history_y = BOARD_Y + 60
    history_h = BOARD_SIZE - 120 - 130 # space for timers and buttons
    py.draw.rect(screen, py.Color("#222222"), (sidebar_x, history_y, sidebar_w, history_h), border_radius=8)
    
    title = get_font(20, True).render("Move History", True, py.Color("white"))
    screen.blit(title, (sidebar_x + 10, history_y + 10))
    py.draw.line(screen, py.Color("#444444"), (sidebar_x + 10, history_y + 35), (sidebar_x + sidebar_w - 10, history_y + 35), 2)
    
    log_font = get_font(16)
    logs = game_state.move_log
    y_off = history_y + 45
    
    for i in range(0, len(logs), 2):
        move_num = (i//2) + 1
        w_move = get_chess_notation(logs[i])
        b_move = get_chess_notation(logs[i+1]) if i+1 < len(logs) else ""
        text = f"{move_num}. {w_move}   {b_move}"
        s = log_font.render(text, True, py.Color("#bbbbbb"))
        if y_off + s.get_height() > history_y + history_h - 10:
            break
        screen.blit(s, (sidebar_x + 15, y_off))
        y_off += 25
        
    # 4. Buttons (Above White Timer)
    resign_btn.update_position(sidebar_x, BOARD_Y + BOARD_SIZE - 165, sidebar_w // 2 - 5, 45)
    draw_btn.update_position(sidebar_x + sidebar_w // 2 + 5, BOARD_Y + BOARD_SIZE - 165, sidebar_w // 2 - 5, 45)
    quit_btn.update_position(sidebar_x, BOARD_Y + BOARD_SIZE - 110, sidebar_w, 45)
    resign_btn.draw(screen)
    draw_btn.draw(screen)
    quit_btn.draw(screen)

def draw_game_state(screen, game_state, valid_moves, square_selected):
    screen.fill(py.Color("#2b2b2b"))
    draw_squares(screen)
    highlight_square(screen, game_state, valid_moves, square_selected)
    draw_pieces(screen, game_state)
    draw_coordinates(screen)

def handle_resize(e):
    global WIDTH, HEIGHT, SCREEN
    WIDTH, HEIGHT = e.w, e.h
    SCREEN = py.display.set_mode((WIDTH, HEIGHT), py.RESIZABLE)
    update_geometry()

def play_game(mode="single"):
    global AI_DEPTH
    is_human_white = True
    if mode == "single":
        is_human_white = color_selection_menu()
        if is_human_white is None: return
        
    SCREEN.fill(py.Color("#2b2b2b"))
    clock = py.time.Clock()
    game_state = chess_engine.game_state()
    update_geometry()
    
    running = True
    square_selected = ()
    player_clicks = []
    valid_moves = []
    game_over = False
    game_over_text = ""

    ai = ai_engine.chess_ai()
    
    white_time = DEFAULT_TIME
    black_time = DEFAULT_TIME
    last_tick = py.time.get_ticks()
    
    ai_thread = None
    ai_move_result = [None]
    ai_calculating = False

    def ai_worker(game_state, is_white):
        move = ai.get_best_move(game_state, AI_DEPTH, is_white)
        ai_move_result[0] = move

    if mode == "single" and not is_human_white:
        import copy
        ai_calculating = True
        ai_thread = threading.Thread(target=ai_worker, args=(copy.deepcopy(game_state), True))
        ai_thread.start()

    resign_btn = ModernButton(0, 0, 100, 45, "Resign", 22, "#883333", "#aa4444")
    draw_btn = ModernButton(0, 0, 100, 45, "Offer Draw", 22, "#555588", "#6666aa")
    quit_btn = ModernButton(0, 0, 100, 45, "Back to Menu", 22, "#444444", "#666666")

    while running:
        current_tick = py.time.get_ticks()
        dt = (current_tick - last_tick) / 1000.0
        last_tick = current_tick
        
        if not game_over and not ai_calculating:
            if game_state.whose_turn():
                white_time -= dt
                if white_time <= 0:
                    game_over = True
                    game_over_text = "Black wins on time"
            else:
                black_time -= dt
                if black_time <= 0:
                    game_over = True
                    game_over_text = "White wins on time"

        if ai_calculating and not ai_thread.is_alive():
            ai_calculating = False
            move = ai_move_result[0]
            if move:
                game_state.move_piece(move[0], move[1], skip_validation=True)
            ai_move_result[0] = None
            
            endgame = game_state.checkmate_stalemate_checker()
            if endgame == 0:
                game_over = True
                game_over_text = "Black wins by checkmate."
            elif endgame == 1:
                game_over = True
                game_over_text = "White wins by checkmate."
            elif endgame == 2:
                game_over = True
                game_over_text = "Draw by Stalemate."

        mouse_pos = py.mouse.get_pos()
        resign_btn.check_hover(mouse_pos)
        draw_btn.check_hover(mouse_pos)
        quit_btn.check_hover(mouse_pos)

        for e in py.event.get():
            if e.type == py.QUIT:
                py.quit(); sys.exit()
            if e.type == py.VIDEORESIZE:
                handle_resize(e)
                
            if quit_btn.is_clicked(mouse_pos, e):
                return
            if draw_btn.is_clicked(mouse_pos, e) and not game_over:
                game_over = True
                game_over_text = "Draw by Agreement."
            if resign_btn.is_clicked(mouse_pos, e) and not game_over:
                game_over = True
                if mode == "single":
                    game_over_text = "You Resigned."
                else:
                    winner = "Black" if game_state.whose_turn() else "White"
                    game_over_text = f"{winner} wins by Resignation."

            elif e.type == py.MOUSEBUTTONDOWN and not ai_calculating and not game_over:
                is_human_turn = True
                if mode == "single":
                    is_human_turn = (game_state.whose_turn() == is_human_white)
                    
                if is_human_turn:
                    x, y = mouse_pos
                    if BOARD_X <= x < BOARD_X + BOARD_SIZE and BOARD_Y <= y < BOARD_Y + BOARD_SIZE:
                        col = (x - BOARD_X) // SQ_SIZE
                        row = (y - BOARD_Y) // SQ_SIZE
                        if square_selected == (row, col):
                            square_selected = ()
                            player_clicks = []
                        else:
                            square_selected = (row, col)
                            player_clicks.append(square_selected)
                            
                        if len(player_clicks) == 2:
                            if (player_clicks[1][0], player_clicks[1][1]) not in valid_moves:
                                square_selected = ()
                                player_clicks = []
                                valid_moves = []
                            else: 
                                game_state.move_piece((player_clicks[0][0], player_clicks[0][1]),
                                                      (player_clicks[1][0], player_clicks[1][1]), skip_validation=False)
                                square_selected = ()
                                player_clicks = []
                                valid_moves = []
                                
                                endgame = game_state.checkmate_stalemate_checker()
                                if endgame == 0:
                                    game_over = True
                                    game_over_text = "Black wins by checkmate."
                                elif endgame == 1:
                                    game_over = True
                                    game_over_text = "White wins by checkmate."
                                elif endgame == 2:
                                    game_over = True
                                    game_over_text = "Draw by Stalemate."
                                elif endgame == 3 and mode == "single":
                                    import copy
                                    ai_calculating = True
                                    # Deepcopy the state so AI calculation doesn't mutate the visual board!
                                    ai_thread = threading.Thread(target=ai_worker, args=(copy.deepcopy(game_state), not is_human_white))
                                    ai_thread.start()
                        else:
                            valid_moves = game_state.get_valid_moves((row, col))
                            if valid_moves is None:
                                valid_moves = []

        draw_game_state(SCREEN, game_state, valid_moves, square_selected)
        draw_timers_and_sidebar(SCREEN, game_state, max(0, white_time), max(0, black_time), resign_btn, draw_btn, quit_btn)
        
        if ai_calculating:
            font = get_font(30)
            text = font.render("AI is thinking...", True, py.Color("gray"))
            SCREEN.blit(text, (BOARD_X + BOARD_SIZE//2 - text.get_width()//2, 10))

        # Performance Fix: Do not calculate endgame constantly!
        # Handled at the moment a move is made.

        if game_over:
            draw_text(SCREEN, game_over_text)

        clock.tick(MAX_FPS)
        py.display.flip()

def color_selection_menu():
    while True:
        SCREEN.fill(py.Color("#2b2b2b"))
        mouse_pos = py.mouse.get_pos()
        
        btn_w, btn_h = int(WIDTH*0.3), 70
        w_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 - 50, btn_w, btn_h, "Play as White", base_color="#eeeeee", hover_color="#ffffff")
        w_btn.text_surface = w_btn.font.render(w_btn.text_input, True, py.Color("black"))
        b_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 + 50, btn_w, btn_h, "Play as Black", base_color="#333333", hover_color="#555555")
        back_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 + 150, btn_w, btn_h, "Back", base_color="#663333", hover_color="#884444")
        
        title = get_font(50, True).render("Choose Color", True, py.Color("white"))
        SCREEN.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//2 - 150))
        
        for b in [w_btn, b_btn, back_btn]:
            b.check_hover(mouse_pos)
            b.draw(SCREEN)
            
        for event in py.event.get():
            if event.type == py.QUIT:
                py.quit(); sys.exit()
            if event.type == py.VIDEORESIZE:
                handle_resize(event)
            if w_btn.is_clicked(mouse_pos, event): return True
            if b_btn.is_clicked(mouse_pos, event): return False
            if back_btn.is_clicked(mouse_pos, event): return None
            
        py.display.update()

def settings_menu():
    global DEFAULT_TIME, AI_DEPTH
    
    while True:
        SCREEN.fill(py.Color("#2b2b2b"))
        mouse_pos = py.mouse.get_pos()
        
        btn_w, btn_h = int(WIDTH*0.25), 60
        
        times = [(60, "Bullet 1 min"), (180, "Blitz 3 min"), (600, "Rapid 10 min")]
        depths = [(1, "Easy (D=1)"), (2, "Medium (D=2)"), (3, "Hard (D=3)")]
        
        back_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT - 100, btn_w, btn_h, "Back", base_color="#663333", hover_color="#884444")
        
        t_title = get_font(40, True).render(f"Time Control: {format_time(DEFAULT_TIME)}", True, py.Color("white"))
        SCREEN.blit(t_title, (WIDTH//4 - t_title.get_width()//2, HEIGHT//4))
        
        t_btns = []
        for i, (secs, label) in enumerate(times):
            b = ModernButton(WIDTH//4 - btn_w//2, HEIGHT//4 + 80 + i*80, btn_w, btn_h, label)
            t_btns.append((b, secs))
            b.check_hover(mouse_pos)
            b.draw(SCREEN)
            
        d_title = get_font(40, True).render(f"AI Difficulty: Depth {AI_DEPTH}", True, py.Color("white"))
        SCREEN.blit(d_title, (3*WIDTH//4 - d_title.get_width()//2, HEIGHT//4))
        
        d_btns = []
        for i, (depth, label) in enumerate(depths):
            b = ModernButton(3*WIDTH//4 - btn_w//2, HEIGHT//4 + 80 + i*80, btn_w, btn_h, label)
            d_btns.append((b, depth))
            b.check_hover(mouse_pos)
            b.draw(SCREEN)
            
        back_btn.check_hover(mouse_pos)
        back_btn.draw(SCREEN)
            
        for event in py.event.get():
            if event.type == py.QUIT:
                py.quit(); sys.exit()
            if event.type == py.VIDEORESIZE:
                handle_resize(event)
            if back_btn.is_clicked(mouse_pos, event):
                return
            for b, secs in t_btns:
                if b.is_clicked(mouse_pos, event):
                    DEFAULT_TIME = secs
            for b, d in d_btns:
                if b.is_clicked(mouse_pos, event):
                    AI_DEPTH = d
                    
        py.display.update()

def menu():
    while True:
        SCREEN.fill(py.Color("#212121")) 
        mouse_pos = py.mouse.get_pos()
        
        btn_w, btn_h = int(WIDTH*0.35), 75
        sp_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 - 40, btn_w, btn_h, "Play vs Computer", base_color="#769656", hover_color="#86a666")
        mp_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 + 50, btn_w, btn_h, "Play vs Friend (Local)", base_color="#555555", hover_color="#777777")
        set_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 + 140, btn_w, btn_h, "Settings", base_color="#555555", hover_color="#777777")
        quit_btn = ModernButton(WIDTH//2 - btn_w//2, HEIGHT//2 + 230, btn_w, btn_h, "Quit", base_color="#883333", hover_color="#aa4444")
        
        title = get_font(80, True).render("CHESS-AI", True, py.Color("#EEEED2"))
        SCREEN.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//2 - 200))
        
        for b in [sp_btn, mp_btn, set_btn, quit_btn]:
            b.check_hover(mouse_pos)
            b.draw(SCREEN)

        for event in py.event.get():
            if event.type == py.QUIT:
                py.quit(); sys.exit()
            if event.type == py.VIDEORESIZE:
                handle_resize(event)
            if sp_btn.is_clicked(mouse_pos, event):
                play_game("single")
            if mp_btn.is_clicked(mouse_pos, event):
                play_game("multi")
            if set_btn.is_clicked(mouse_pos, event):
                settings_menu()
            if quit_btn.is_clicked(mouse_pos, event):
                py.quit(); sys.exit()
                
        py.display.update()

if __name__ == "__main__":
    menu()
