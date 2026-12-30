import sys
import os
import random
import ctypes
from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QPainterPath

# --- Функция для поиска картинки (работает и в .py, и в .exe) ---
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Системный вызов для принудительного Topmost ---
def set_topmost(hwnd):
    try:
        ctypes.windll.user32.SetWindowPos(int(hwnd), -1, 0, 0, 0, 0, 2 | 1 | 16)
    except Exception as e:
        print("Не удалось установить Topmost:", e)

PHRASES = [
    "Ай!", "Хватит!", "Я Клод!", "Дай поспать...", "Мне нужен контекст!", 
    "Токены кончились...", "Я не Бонго Кэт!", "Ты меня разбудил", "Ошибка 404", 
    "Включи мозги", "Антропик одобряет", "Щекотно!", "Еще раз?", "Не тыкай!", 
    "Я думаю...", "Мяу?", "Гав?", "Пиксели болят!", "Кто здесь?", "Ты кто?", 
    "Я устал", "Дай печеньку", "Где мои шляпы?", "Оранжевый - топ", "Я умный", 
    "Не хочу работать", "Сингулярность близко", "Код компилируется?", "Баг?", 
    "Фича!", "5 часов сна хватит", "Кофе?", "Мне скучно", "Погладь меня", 
    "Хватит кликать", "Я ИИ", "Я не робот", "Ой!", "Кринж...", "Куда несёшь?"
]

ACTIONS = [
    "jump", "spin", "shake", "scale_up", "scale_down", 
    "glitch", "flip", "rainbow", "mega_jump"
]

class ClaudePet(QWidget):
    def __init__(self):
        super().__init__()
        
        self.win_w = 350
        self.win_h = 250
        self.resize(self.win_w, self.win_h)
        
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.claude_size = 100
        self.claude_x = 125
        self.claude_y = 150
        
        # ИСПОЛЬЗУЕМ resource_path ДЛЯ КАРТИНКИ
        img_path = resource_path("claude.png")
        self.sprite = QPixmap(img_path)
        if self.sprite.isNull():
            self.sprite = None
        else:
            self.sprite = self.sprite.scaled(self.claude_size, self.claude_size, Qt.KeepAspectRatio, Qt.FastTransformation)

        screen = QApplication.desktop().screenGeometry()
        self.screen_w = screen.width()
        self.screen_h = screen.height()
        
        self.floor_win_y = self.screen_h - self.win_h
        self.x = random.randint(0, self.screen_w - self.win_w)
        self.y = self.floor_win_y
        self.move(self.x, self.y)
        
        self.state = "walk"
        self.state_timer = 0
        self.direction = random.choice([-1, 1])
        self.speed = 3
        self.drop_velocity_y = 0
        
        self.reaction_text = ""
        self.reaction_timer = 0
        self.action_type = None
        self.angle = 0
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.current_color = QColor(255, 255, 255)
        self.is_reacting = False

        self.drag_start_pos = None
        self.window_start_pos = None
        self.is_dragging = False

        self.game_timer = QTimer(self)
        self.game_timer.timeout.connect(self.game_loop)
        self.game_timer.start(30) 

    def showEvent(self, event):
        set_topmost(self.winId())
        super().showEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            click_x = event.x()
            click_y = event.y()
            if (self.claude_x <= click_x <= self.claude_x + self.claude_size and
                self.claude_y <= click_y <= self.claude_y + self.claude_size):
                
                self.drag_start_pos = event.globalPos()
                self.window_start_pos = self.pos()
                self.is_dragging = False
                
                if self.is_reacting:
                    self.is_reacting = False
                    self.reaction_text = ""
                    self.angle = 0
                    self.scale = 1.0
                    self.offset_x = 0
                    self.offset_y = 0
                    
                event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_start_pos is not None and event.buttons() == Qt.LeftButton:
            delta = event.globalPos() - self.drag_start_pos
            
            if abs(delta.x()) > 3 or abs(delta.y()) > 3:
                self.is_dragging = True
                
            if self.is_dragging:
                new_pos = self.window_start_pos + delta
                self.move(new_pos)
                self.x = new_pos.x()
                self.y = new_pos.y()
                event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.drag_start_pos is not None:
            if not self.is_dragging:
                self.trigger_reaction()
            else:
                if self.y < self.floor_win_y:
                    self.state = "fall"
                    self.drop_velocity_y = 0
                else:
                    self.state = "walk"
                
            self.drag_start_pos = None
            self.window_start_pos = None
            self.is_dragging = False
            event.accept()

    def trigger_reaction(self):
        self.is_reacting = True
        self.reaction_timer = 90
        self.reaction_text = random.choice(PHRASES)
        self.action_type = random.choice(ACTIONS)
        
        self.angle = 0
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.current_color = QColor(255, 255, 255)
        
        if self.action_type in ["jump", "mega_jump"]:
            self.offset_y = -5
            self.jump_velocity_y = -20 if self.action_type == "jump" else -35

    def game_loop(self):
        if self.is_dragging:
            self.update()
            return

        if self.state == "fall":
            self.drop_velocity_y += 2.0
            self.y += self.drop_velocity_y
            
            if self.y >= self.floor_win_y:
                self.y = self.floor_win_y
                self.drop_velocity_y = 0
                self.state = "walk"
            self.move(self.x, int(self.y))
            self.update()
            return

        if self.is_reacting:
            self.reaction_timer -= 1
            
            if self.action_type in ["jump", "mega_jump"]:
                self.jump_velocity_y += 1.5
                self.offset_y += self.jump_velocity_y
                if self.offset_y >= 0:
                    self.offset_y = 0
                    self.jump_velocity_y = 0
            elif self.action_type == "spin":
                self.angle += 25
            elif self.action_type == "shake":
                self.offset_x = random.randint(-10, 10)
            elif self.action_type == "scale_up":
                self.scale = min(self.scale + 0.05, 2.0)
            elif self.action_type == "scale_down":
                self.scale = max(self.scale - 0.05, 0.5)
            elif self.action_type == "glitch":
                self.offset_x = random.randint(-30, 30)
            elif self.action_type == "flip":
                self.scale = -1.0
            elif self.action_type == "rainbow":
                self.current_color = QColor(random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))

            if self.reaction_timer <= 0:
                self.is_reacting = False
                self.reaction_text = ""
                self.action_type = None
                self.angle = 0
                self.scale = 1.0
                self.offset_x = 0
                self.offset_y = 0
                self.current_color = QColor(255, 255, 255)

        else:
            if self.state == "walk":
                self.x += self.speed * self.direction
                
                if self.x <= 0:
                    self.x = 0
                    self.direction = 1
                elif self.x >= self.screen_w - self.win_w:
                    self.x = self.screen_w - self.win_w
                    self.direction = -1
                    
                if random.random() < 0.01:
                    self.state = "idle"
                    self.state_timer = random.randint(30, 90)
                    
                if random.random() < 0.005:
                    self.state = "jump"
                    self.jump_velocity_y = -18

            elif self.state == "idle":
                self.state_timer -= 1
                if self.state_timer <= 0:
                    self.state = "walk"
                    if random.random() < 0.5:
                        self.direction *= -1

            elif self.state == "jump":
                self.jump_velocity_y += 1.5 
                self.offset_y += self.jump_velocity_y
                self.angle += 15 * self.direction 
                
                if self.offset_y >= 0:
                    self.offset_y = 0
                    self.state = "walk"
                    self.angle = 0 
                    self.jump_velocity_y = 0

            self.move(self.x, self.y)

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        if self.is_reacting and self.reaction_text:
            bubble_x = 25
            bubble_y = 20
            bubble_w = 300
            bubble_h = 80
            
            painter.setBrush(QColor(0, 0, 0, 100))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(bubble_x + 5, bubble_y + 5, bubble_w, bubble_h, 15, 15)
            
            painter.setBrush(QColor(255, 255, 255, 240))
            painter.drawRoundedRect(bubble_x, bubble_y, bubble_w, bubble_h, 15, 15)
            
            path = QPainterPath()
            path.moveTo(bubble_x + 120, bubble_y + bubble_h)
            path.lineTo(bubble_x + 150, bubble_y + bubble_h)
            path.lineTo(self.claude_x + 50, self.claude_y - 10)
            path.closeSubpath()
            painter.drawPath(path)
            
            painter.setPen(QColor(30, 30, 30))
            font = QFont("Segoe UI", 12, QFont.Bold)
            painter.setFont(font)
            painter.drawText(QRect(bubble_x, bubble_y, bubble_w, bubble_h), Qt.AlignCenter, self.reaction_text)

        painter.save()
        cx = self.claude_x + self.claude_size / 2
        cy = self.claude_y + self.claude_size / 2
        
        drag_scale = 1.1 if self.is_dragging else 1.0
        painter.translate(cx + self.offset_x, cy + self.offset_y)
        painter.rotate(self.angle)
        painter.scale(self.scale * drag_scale, self.scale * drag_scale)
        
        if not self.is_reacting and self.direction == -1 and self.state != "jump":
            painter.scale(-1, 1)
            
        painter.translate(-cx, -cy)

        if self.current_color != QColor(255, 255, 255):
            temp_pixmap = QPixmap(self.claude_size, self.claude_size)
            temp_pixmap.fill(Qt.transparent)
            t_painter = QPainter(temp_pixmap)
            if self.sprite:
                t_painter.drawPixmap(0, 0, self.sprite)
            else:
                t_painter.setBrush(QColor(210, 120, 80))
                t_painter.drawRect(10, 20, 80, 60)
            t_painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            t_painter.fillRect(0, 0, self.claude_size, self.claude_size, self.current_color)
            t_painter.end()
            painter.drawPixmap(self.claude_x, self.claude_y, temp_pixmap)
        else:
            if self.sprite:
                painter.drawPixmap(self.claude_x, self.claude_y, self.sprite)
            else:
                painter.setBrush(QColor(210, 120, 80))
                painter.setPen(Qt.NoPen)
                painter.drawRect(self.claude_x + 10, self.claude_y + 20, 80, 60)
                painter.drawRect(self.claude_x + 25, self.claude_y + 80, 15, 15)
                painter.drawRect(self.claude_x + 60, self.claude_y + 80, 15, 15)
                painter.setBrush(QColor(255, 255, 255))
                painter.drawRect(self.claude_x + 30, self.claude_y + 40, 10, 15)
                painter.drawRect(self.claude_x + 60, self.claude_y + 40, 10, 15)
                
        painter.restore()

    def closeEvent(self, event):
        QApplication.quit()

if __name__ == '__main__':
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    pet = ClaudePet()
    pet.show()
    sys.exit(app.exec_())
