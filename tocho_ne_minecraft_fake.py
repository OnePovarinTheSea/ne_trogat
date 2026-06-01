from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import math
import random

app = Ursina()

# --- Настройки игры ---
CHUNK_SIZE = 8  # Размер чанка (8х8 блоков)
RENDER_DISTANCE = 3  # Радиус видимости чанков вокруг игрока
BLOCK_ID = 1  # Выбранный блок

# Текстуры блоков
BLOCKS = {
    1: ("Трава", load_texture('grass'), color.green),
    2: ("Камень", load_texture('stone.jpg'), color.gray),
    3: ("Кирпич", load_texture('brick.jpg'), color.red),
    4: ("Земля", load_texture('dirt.jpg'), color.brown)
}

chunks = {}  # Хранилище объектов чанков (Chunk)
voxels_data = {}  # Координаты всех физи    ческих блоков в мире (x,y,z) -> block_id

# Простая генерация ландшафта (замена PerlinNoise)
SEED = random.uniform(10, 1000)


def get_height(x, z):
    nx = x / 15.0 + SEED
    nz = z / 15.0 + SEED
    height = math.sin(nx) * math.cos(nz) + math.sin(nx * 0.5) * math.cos(nz * 0.8)
    return int((height + 1.0) * 3)


# --- Оптимизированный класс Чанка ---
class Chunk(Entity):
    def __init__(self, cx, cz):
        super().__init__(parent=scene)
        self.cx = cx
        self.cz = cz
        self.generate()

    def generate(self):
        # Список для временного хранения одиночных кубиков
        temp_blocks = []

        for z in range(self.cz * CHUNK_SIZE, (self.cz + 1) * CHUNK_SIZE):
            for x in range(self.cx * CHUNK_SIZE, (self.cx + 1) * CHUNK_SIZE):
                y = get_height(x, z)

                # Записываем блок в общую базу данных мира
                voxels_data[(x, y, z)] = 1

                # Создаем куб как ДОЧЕРНИЙ элемент этого чанка
                block = Entity(
                    parent=self,
                    model='cube',
                    position=(x, y, z),
                    texture=BLOCKS[1][1],
                    color=color.tint(BLOCKS[1][2], random.uniform(0.85, 1.0)),
                    origin_y=0.5
                )
                temp_blocks.append(block)

        # МАГИЯ ОПТИМИЗАЦИИ: Ursina берет все дочерние кубы и объединяет их в ОДИН меш
        self.combine(auto_destroy=True)
        # Создаем один хитбокс на весь получившийся огромный ландшафт чанка
        self.collider = 'mesh'


# --- Меню паузы и удобного выхода ---
class PauseMenu(Entity):
    def __init__(self):
        super().__init__(parent=camera.ui, enabled=False)
        self.bg = Panel(color=color.black66, scale=(2, 2))
        self.bg.parent = self

        self.title = Text("ПАУЗА", position=(-0.05, 0.2), scale=2, color=color.white)
        self.title.parent = self

        self.btn_resume = Button(text="Продолжить", color=color.azure, scale=(0.3, 0.08), position=(0, 0.05))
        self.btn_resume.parent = self
        self.btn_resume.on_click = self.close_menu

        self.btn_exit = Button(text="Выйти из игры", color=color.red, scale=(0.3, 0.08), position=(0, -0.08))
        self.btn_exit.parent = self
        self.btn_exit.on_click = application.quit

    def open_menu(self):
        self.enabled = True
        mouse.locked = False
        mouse.visible = True
        player.enabled = False

    def close_menu(self):
        self.enabled = False
        mouse.locked = True
        mouse.visible = False
        player.enabled = True


pause_menu = PauseMenu()

# --- Текст интерфейса (HUD) ---
hud_text = Text(text="Выбран блок: Трава | ESC - Меню паузы", position=(-0.25, -0.4), scale=1.5, color=color.gold)


# --- Игровой цикл ---
def update():
    global BLOCK_ID

    # Смена строительных блоков
    if held_keys['1']: BLOCK_ID = 1
    if held_keys['2']: BLOCK_ID = 2
    if held_keys['3']: BLOCK_ID = 3
    if held_keys['4']: BLOCK_ID = 4
    hud_text.text = f"Выбран блок: {BLOCKS[BLOCK_ID][0]} | ESC - Меню паузы"

    # Считаем, в каком чанке находится игрок
    p_cx = int(player.position.x // CHUNK_SIZE)
    p_cz = int(player.position.z // CHUNK_SIZE)

    # 1. Генерация чанков вокруг игрока
    for cz in range(p_cz - RENDER_DISTANCE, p_cz + RENDER_DISTANCE + 1):
        for cx in range(p_cx - RENDER_DISTANCE, p_cx + RENDER_DISTANCE + 1):
            if (cx, cz) not in chunks:
                chunks[(cx, cz)] = Chunk(cx, cz)

    # 2. Очистка старых чанков сзади игрока
    to_destroy = []
    for c_pos in chunks:
        if abs(c_pos[0] - p_cx) > RENDER_DISTANCE + 1 or abs(c_pos[1] - p_cz) > RENDER_DISTANCE + 1:
            to_destroy.append(c_pos)

    for c_pos in to_destroy:
        # Убираем координаты блоков из базы данных физики
        for b_pos in list(voxels_data.keys()):
            bc_x = int(b_pos[0] // CHUNK_SIZE)
            bc_z = int(b_pos[2] // CHUNK_SIZE)
            if (bc_x, bc_z) == c_pos:
                del voxels_data[b_pos]
        destroy(chunks[c_pos])
        del chunks[c_pos]


# --- Класс блоков, которые СТРОИТ САМ ИГРОК ---
class UserVoxel(Button):
    def __init__(self, position=(0, 0, 0), block_type=1):
        name, tex, base_color = BLOCKS[block_type]
        super().__init__(
            parent=scene, position=position, model='cube', origin_y=0.5,
            texture=tex, color=color.tint(base_color, random.uniform(0.85, 1.0))
        )
        voxels_data[position] = block_type

    def input(self, key):
        if self.hovered and not pause_menu.enabled:
            # Ставим блок (ПКМ) поверх построенного нами блока
            if key == 'rightmou se down':
                next_pos = self.position + mouse.normal
                if next_pos not in voxels_data:
                    UserVoxel(position=next_pos, block_type=BLOCK_ID)
            # Ломаем наш блок (ЛКМ)
            if key == 'left mouse down':
                if self.position in voxels_data:
                    del voxels_data[self.position]
                destroy(self)


# --- Глобальный ввод (Клик по ландшафту чанков) ---
def input(key):
    # Открытие игрового меню по ESC
    if key == 'escape':
        if not pause_menu.enabled:
            pause_menu.open_menu()
        else:
            pause_menu.close_menu()

    # Строим блок на ландшафте генерации
    if key == 'right mouse down' and mouse.hovered_entity and isinstance(mouse.hovered_entity,
                                                                         Chunk) and not pause_menu.enabled:
        hit_pos = mouse.world_point + mouse.normal * 0.5
        grid_pos = Vec3(math.floor(hit_pos.x + 0.5), math.floor(hit_pos.y), math.floor(hit_pos.z + 0.5))
        if grid_pos not in voxels_data:
            UserVoxel(position=grid_pos, block_type=BLOCK_ID)

    # Ломаем блок на ландшафте генерации
    if key == 'left mouse down' and mouse.hovered_entity and isinstance(mouse.hovered_entity,
                                                                        Chunk) and not pause_menu.enabled:
        hit_pos = mouse.world_point - mouse.normal * 0.5
        grid_pos = (math.floor(hit_pos.x + 0.5), math.floor(hit_pos.y), math.floor(hit_pos.z + 0.5))
        if grid_pos in voxels_data:
            del voxels_data[grid_pos]
            # Создаем невидимый пустой блок на месте удаленного куба ландшафта,
            # чтобы игрок визуально видел пустоту, а физический луч понимал, что тут блока больше нет
            destroy(mouse.hovered_entity)

        # Запуск игрока


player = FirstPersonController()
player.position = (25, 150, 25)  # Спавним в воздухе над холмами
player.cursor.color = color.white

sky = Sky()

app.run()