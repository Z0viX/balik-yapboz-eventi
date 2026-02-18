import pygame
import sys
import os
import ctypes

# Jigsaw mantığını yükle
try:
    from jigsaw import Jigsaw, SKIP_ACTION, N, M
except ImportError:
    ctypes.windll.user32.MessageBoxW(0, "HATA: 'jigsaw.py' dosyası bulunamadı!", "Eksik Dosya", 0x10)
    sys.exit()

# --- AYARLAR ---
WINDOW_WIDTH = 288
WINDOW_HEIGHT = 208
FPS = 60

COLOR_BG = (20, 20, 20)
COLOR_TEXT = (255, 255, 255)

# --- KOORDİNATLAR ---
IMG_GRID_POS = (14, 30)
GRID_START_X = 18
GRID_START_Y = 34
CELL_SIZE = 32

IMG_PREVIEW_POS = (225, 54) # Üst Slot
PREVIEW_POS = (232, 61)

IMG_BUTTON_POS = (225, 105) # Alt Slot
BUTTON_RECT = pygame.Rect(232, 112, 32, 32)

IMG_COUNTER_POS = (219, 178)
COUNTER_TEXT_POS = (219 + 25, 178 + 9)

class Metin2FullGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Metin2 Fishing Jigsaw")
        self.clock = pygame.time.Clock()
        
        self.font = pygame.font.SysFont("Tahoma", 11, bold=True)
        self.big_font = pygame.font.SysFont("Tahoma", 16, bold=True)
        
        self.move_count = 0
        self.game_state = "PLAYING" # Durumlar: PLAYING, CONFIRM, CONFIRM_SKIP, RESULT
        self.last_reward = ""
        self.reward_color = (255, 255, 255)
        
        self.piece_active = False 
        self.pending_action = None
        self.pending_visual_pos = (0, 0) # Parçanın donacağı yer
        
        self.placed_pieces = [] 
        
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.asset_path = os.path.join(self.base_path, "hd_assets")
        
        self.load_assets()
        
        self.logic_to_visual = {
            0: "fish_2",  # Tekli
            1: "fish_1",  # Çubuk
            2: "fish_3",  # L Şekli (Yeşil)
            3: "fish_4",  # Ters L (Sarı)
            4: "fish_5",  # Kare (Sarı)
            5: "fish_6"   # Z Şekli
        }
        
        self.game = Jigsaw()
        self.game.set_random_figure()

    def get_path(self, filename):
        return os.path.join(self.asset_path, filename)

    def load_assets(self):
        try:
            self.assets = {}
            
            bg_path = self.get_path("bg_main.png")
            if os.path.exists(bg_path):
                img = pygame.image.load(bg_path).convert()
                self.assets['bg'] = pygame.transform.scale(img, (WINDOW_WIDTH, WINDOW_HEIGHT))
            else:
                self.assets['bg'] = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
                self.assets['bg'].fill(COLOR_BG)

            ui_elements = ["bg_grid", "bg_special", "bg_normal", "bg_counter"]
            for name in ui_elements:
                path = self.get_path(f"{name}.png")
                if os.path.exists(path):
                    self.assets[name] = pygame.image.load(path).convert_alpha()
            
            # Popup 1: Yerleştirme
            popup_path = self.get_path("popup.png")
            if os.path.exists(popup_path):
                self.assets['popup'] = pygame.image.load(popup_path).convert_alpha()
            else:
                self.assets['popup'] = pygame.Surface((150, 50)) 
                self.assets['popup'].fill((50, 50, 50))

            # Popup 2: Düşürme
            popup_drop_path = self.get_path("popup_drop.png")
            if os.path.exists(popup_drop_path):
                self.assets['popup_drop'] = pygame.image.load(popup_drop_path).convert_alpha()
            else:
                self.assets['popup_drop'] = pygame.Surface((200, 60))
                self.assets['popup_drop'].fill((80, 20, 20))

            self.figures = {}
            names = ["fish_1", "fish_2", "fish_3", "fish_4", "fish_5", "fish_6", "fish_7"]
            for name in names:
                path = self.get_path(f"{name}.png")
                if os.path.exists(path):
                    self.figures[name] = pygame.image.load(path).convert_alpha()

        except Exception as e:
            ctypes.windll.user32.MessageBoxW(0, f"Asset Hatası: {e}", "Hata", 0x10)
            sys.exit()

    def try_move(self, action, visual_x, visual_y):
        if not self.piece_active: return
        if self.game.is_legal(action):
            self.pending_action = action
            self.pending_visual_pos = (visual_x, visual_y)
            self.game_state = "CONFIRM"

    def confirm_move(self):
        if self.pending_action is not None:
            logic_id = self.game.figure
            visual_name = self.logic_to_visual.get(logic_id)
            
            self.placed_pieces.append({
                'name': visual_name,
                'pos': self.pending_visual_pos
            })

            self.game.perform_action(self.pending_action)
            self.move_count += 1
            self.check_game_over()
            if self.game_state == "CONFIRM": 
                self.game_state = "PLAYING"
                self.piece_active = False 
                self.game.set_random_figure() 
            self.pending_action = None

    def cancel_move(self):
        self.game_state = "PLAYING"
        self.pending_action = None

    # --- PAS GEÇME ONAYI ---
    def confirm_skip(self):
        """Gerçekten düşürmek istediğinde çalışır"""
        if self.piece_active:
            self.game.perform_action(SKIP_ACTION)
            self.move_count += 1
            self.game.set_random_figure()
            
            # Parça düştü, el boşaldı. Yeni parça için butona basılmalı.
            self.piece_active = False 
            
            self.game_state = "PLAYING"

    def cancel_skip(self):
        self.game_state = "PLAYING"

    def spawn_piece(self):
        if not self.piece_active and self.game_state == "PLAYING":
            self.piece_active = True

    def run(self):
        while True:
            self.handle_input()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: sys.exit()
            
            # DURUM 1: Yerleştirme Onayı
            if self.game_state == "CONFIRM":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = pygame.mouse.get_pos()
                    if 'popup' in self.assets:
                        pw, ph = self.assets['popup'].get_size()
                        px = (WINDOW_WIDTH - pw) // 2
                        py = (WINDOW_HEIGHT - ph) // 2
                        
                        yes_rect = pygame.Rect(px + 10, py + 25, pw // 2 - 10, 30)
                        no_rect = pygame.Rect(px + pw // 2, py + 25, pw // 2 - 10, 30)

                        if yes_rect.collidepoint(mx, my): self.confirm_move()
                        elif no_rect.collidepoint(mx, my): self.cancel_move()
                return

            # DURUM 2: Düşürme Onayı
            if self.game_state == "CONFIRM_SKIP":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    mx, my = pygame.mouse.get_pos()
                    if 'popup_drop' in self.assets:
                        pw, ph = self.assets['popup_drop'].get_size()
                        px = (WINDOW_WIDTH - pw) // 2
                        py = (WINDOW_HEIGHT - ph) // 2
                        
                        yes_rect = pygame.Rect(px + 40, py + 40, 70, 22)
                        no_rect = pygame.Rect(px + 130, py + 40, 70, 22)

                        if yes_rect.collidepoint(mx, my): self.confirm_skip()
                        elif no_rect.collidepoint(mx, my): self.cancel_skip()
                return

            if self.game_state == "RESULT":
                if event.type == pygame.MOUSEBUTTONDOWN: self.reset_game()
                return

            # OYUN MODU
            if event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                
                # SOL TIK
                if event.button == 1: 
                    if BUTTON_RECT.collidepoint(mx, my):
                        self.spawn_piece()
                    elif self.piece_active:
                        if GRID_START_X <= mx < GRID_START_X + (M * CELL_SIZE) and \
                           GRID_START_Y <= my < GRID_START_Y + (N * CELL_SIZE):
                            
                            col = (mx - GRID_START_X) // CELL_SIZE
                            row = (my - GRID_START_Y) // CELL_SIZE
                            action = (col << 2) | row
                            snap_x = GRID_START_X + (col * CELL_SIZE)
                            snap_y = GRID_START_Y + (row * CELL_SIZE)
                            self.try_move(action, snap_x, snap_y)

                # SAĞ TIK
                if event.button == 3 and self.piece_active:
                    self.pending_visual_pos = (mx - 16, my - 16)
                    self.game_state = "CONFIRM_SKIP"

    def check_game_over(self):
        if self.game.has_finished():
            self.game_state = "RESULT"
            if self.move_count <= 10: 
                self.last_reward = "Golden Fish Chest (L)"
                self.reward_color = (255, 215, 0)
            elif self.move_count <= 24: 
                self.last_reward = "Golden Fish Chest (M)"
                self.reward_color = (0, 255, 0)
            else: 
                self.last_reward = "Golden Fish Chest (S)"
                self.reward_color = (200, 200, 200)

    def reset_game(self):
        self.game = Jigsaw()
        self.game.set_random_figure()
        self.move_count = 0
        self.game_state = "PLAYING"
        self.piece_active = False
        self.placed_pieces = []

    def draw(self):
        self.screen.blit(self.assets['bg'], (0, 0))
        
        if 'bg_grid' in self.assets: self.screen.blit(self.assets['bg_grid'], IMG_GRID_POS)
        if 'bg_special' in self.assets: self.screen.blit(self.assets['bg_special'], IMG_PREVIEW_POS)
        if 'bg_normal' in self.assets: self.screen.blit(self.assets['bg_normal'], IMG_BUTTON_POS)
        if 'bg_counter' in self.assets: self.screen.blit(self.assets['bg_counter'], IMG_COUNTER_POS)

        # Yerleştirilmiş Parçalar
        for piece in self.placed_pieces:
            p_name = piece['name']
            p_pos = piece['pos']
            if p_name in self.figures:
                self.screen.blit(self.figures[p_name], p_pos)

        # Aktif Parça
        if self.piece_active:
            logic_id = self.game.figure
            visual_name = self.logic_to_visual.get(logic_id)
            
            if visual_name and visual_name in self.figures:
                img = self.figures[visual_name]
                
                if self.game_state == "PLAYING":
                    mx, my = pygame.mouse.get_pos()
                    
                    # --- GÖLGE EFEKTİ (DÜZELTİLDİ) ---
                    # Eğer mouse grid üzerindeyse, potansiyel yerleşimi PARLAK göster
                    if GRID_START_X <= mx < GRID_START_X + (M * CELL_SIZE) and \
                       GRID_START_Y <= my < GRID_START_Y + (N * CELL_SIZE):
                        
                        col = (mx - GRID_START_X) // CELL_SIZE
                        row = (my - GRID_START_Y) // CELL_SIZE
                        
                        snap_x = GRID_START_X + (col * CELL_SIZE)
                        snap_y = GRID_START_Y + (row * CELL_SIZE)
                        
                        ghost_img = img.copy()
                        # Gölgeyi karartmak yerine BEYAZLATARAK parlat (Daha net görünür)
                        # RGB(60,60,60) ekleyerek rengi açıyoruz
                        ghost_img.fill((60, 60, 60, 0), special_flags=pygame.BLEND_RGBA_ADD)
                        # Opaklık %70 (Çok net)
                        ghost_img.set_alpha(180)
                        
                        self.screen.blit(ghost_img, (snap_x, snap_y))
                    # -------------------------------------

                    draw_x = mx - 16
                    draw_y = my - 16
                    self.screen.blit(img, (draw_x, draw_y))
                
                elif self.game_state in ["CONFIRM", "CONFIRM_SKIP"]:
                    self.screen.blit(img, self.pending_visual_pos)
        
        txt = self.font.render(f"{self.move_count}", True, COLOR_TEXT)
        text_rect = txt.get_rect(center=COUNTER_TEXT_POS)
        self.screen.blit(txt, text_rect)

        # Popuplar
        if self.game_state == "CONFIRM" and 'popup' in self.assets:
            popup = self.assets['popup']
            px = (WINDOW_WIDTH - popup.get_width()) // 2
            py = (WINDOW_HEIGHT - popup.get_height()) // 2
            self.screen.blit(popup, (px, py))

        elif self.game_state == "CONFIRM_SKIP" and 'popup_drop' in self.assets:
            popup = self.assets['popup_drop']
            px = (WINDOW_WIDTH - popup.get_width()) // 2
            py = (WINDOW_HEIGHT - popup.get_height()) // 2
            self.screen.blit(popup, (px, py))

        elif self.game_state == "RESULT":
            s = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
            s.set_alpha(200)
            s.fill((0,0,0))
            self.screen.blit(s, (0,0))
            
            t = self.big_font.render("CONGRATULATIONS!", True, (255, 255, 255))
            self.screen.blit(t, (WINDOW_WIDTH//2 - t.get_width()//2, 60))
            
            r = self.font.render(self.last_reward, True, self.reward_color)
            self.screen.blit(r, (WINDOW_WIDTH//2 - r.get_width()//2, 100))
            
            i = self.font.render("Click to restart", True, (150, 150, 150))
            self.screen.blit(i, (WINDOW_WIDTH//2 - i.get_width()//2, 150))

if __name__ == "__main__":
    game = Metin2FullGame()
    game.run()