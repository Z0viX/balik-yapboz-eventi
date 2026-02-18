import pygame
import os
import sys

# Dosya yolları
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
ASSETS_PATH = os.path.join(BASE_PATH, "hd_assets")
# PNG formatındaki büyük resim
SOURCE_IMG = os.path.join(ASSETS_PATH, "fishingevnet001.png") 

# Metin2 .sub dosyalarından alınan KESİN koordinatlar
# Format: (x, y, w, h)
REGIONS = {
    # Arayüz
    "bg_grid":      (0, 0, 200, 136),    
    "bg_special":   (205, 0, 46, 46),    
    "bg_normal":    (205, 46, 46, 46),   
    "bg_counter":   (205, 95, 51, 18),   
    
    # Parçalar (Orijinal İsimleriyle)
    "fish_1":       (0, 139, 32, 96),    # Uzun Çubuk
    "fish_2":       (0, 235, 32, 32),    # Tekli Kare
    "fish_3":       (192, 139, 64, 64),  # Büyük Kare (2x2)
    "fish_4":       (128, 139, 64, 64),  # L Şekli
    "fish_5":       (32, 203, 64, 64),   # Ters L Şekli
    "fish_6":       (96, 203, 96, 64),   # Z Şekli
    "fish_7":       (32, 139, 96, 64),   # S Şekli (Yedek)
}

def extract_images():
    pygame.init()
    
    if not os.path.exists(SOURCE_IMG):
        print(f"HATA: {SOURCE_IMG} bulunamadı!")
        return

    try:
        source = pygame.image.load(SOURCE_IMG)
        print("Resimler kesiliyor...")
        
        for name, (x, y, w, h) in REGIONS.items():
            try:
                rect = pygame.Rect(x, y, w, h)
                sub_img = source.subsurface(rect)
                save_path = os.path.join(ASSETS_PATH, f"{name}.png")
                pygame.image.save(sub_img, save_path)
                print(f"OK: {name}.png")
            except ValueError:
                print(f"HATA: {name} koordinatları hatalı!")

        print("\nTamamlandı!")

    except Exception as e:
        print(f"Hata: {e}")

if __name__ == "__main__":
    extract_images()