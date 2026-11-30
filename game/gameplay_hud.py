"""배터리·권선 HUD와 게임 시간 기반 전류 효과."""
from dataclasses import dataclass, field
from math import sin, tau
from game_framework import UITransform, draw_rect

LIVE = ((217,255,246),(108,222,248),(30,162,228),(13,82,147))
EMPTY = ((39,58,72),(26,42,56),(20,33,47),(13,23,34))

@dataclass
class HudEffects:
    time: float = 0.
    hp: int | None = None
    stock: int | None = None
    hurt: dict = field(default_factory=dict)
    battery_flash: float = 0.
    changed_slots: tuple = ()

    def observe(self, hp, stock):
        if self.hp is not None and hp < self.hp:
            self.hurt.update({i: .32 for i in range(hp, self.hp)})
        if self.stock is not None and stock != self.stock:
            self.battery_flash = .28
            self.changed_slots = tuple(range(3-max(stock,self.stock),3-min(stock,self.stock)))
        self.hp, self.stock = hp, stock

    def advance(self, dt, hp, stock):
        self.time += dt
        self.hurt = {i: t-dt for i,t in self.hurt.items() if t > dt}
        self.battery_flash = max(0., self.battery_flash-dt)
        self.observe(hp, stock)


def draw_gameplay_hud(level, viewport):
    vx,vy,width,height = viewport
    if min(width,height) <= 0:
        return
    scale = max(1,int(height//360))
    transform = UITransform((vx+12*scale,vy+12*scale,166*scale,42*scale),(166,42))
    fx = level.hud_effects
    fx.observe(level.player.hp,level.cast_charges)
    def rect(x,y,w,h,color,opacity=1.):
        draw_rect(transform,(x,y,x+w,y+h),color,opacity)

    # 복귀 배선과 물리적 고정점. 정보보다 대비를 낮춘다.
    rect(24,35,137,3,(12,21,30))
    rect(25,35,135,1,(101,78,67))
    rect(25,36,135,1,(49,52,60))
    rect(159,26,2,10,(82,66,60))
    rect(159,25,2,2,(192,147,110))
    for x in (70,119):
        rect(x,34,4,5,(21,33,43))
        rect(x,34,3,1,(84,111,126))
        rect(x,35,1,3,(62,82,98))
    # 배터리 옆면 접점과 절연 소켓, 권선의 중심축.
    rect(23,18,10,5,(135,78,51))
    rect(23,18,10,1,(239,187,140))
    rect(24,19,8,2,(199,129,83))
    rect(31,13,10,15,(17,27,37))
    rect(32,14,2,12,(68,91,109))
    rect(35,12,3,17,(41,56,70))
    rect(35,12,2,2,(133,164,178))
    rect(38,16,125,9,(17,26,35))
    rect(39,16,124,2,(48,65,80))
    rect(39,23,124,2,(9,17,25))
    rect(162,17,3,6,(60,79,93))
    rect(162,17,2,1,(125,153,166))
    for i in range(level.player.MAX_HP):
        x = 40+i*24
        live = i < level.player.hp
        colors = LIVE if live else EMPTY
        rect(x+4,28,17,2,colors[3])
        rect(x+18,24,3,5,colors[3])
        rect(x+7,29,11,1,colors[2] if live else colors[3])
        rect(x+19,10,4,2,colors[1])
        rect(x+22,12,2,2,colors[3])
        # 비스듬한 감김을 동일한 정수 픽셀 격자로 그린다.
        for row in range(20):
            left = x+(19-row)//2
            span = 13 if 1 < row < 18 else 11
            color = colors[0 if row < 5 else 1 if row < 11 else 2 if row < 17 else 3]
            rect(left-1,9+row,span+3,1,colors[3])
            rect(left,9+row,span,1,color)
            if row < 16:
                rect(left+span-1,9+row,1,1,colors[2])
        phase = (fx.time*1.35-i*.19)%2.2
        if live and phase < .55:
            row = int(phase/.55*16)+1
            left = x+(19-row)//2
            rect(left+1,9+row,9,1,(237,255,252),.45)
        if i in fx.hurt:
            strength = fx.hurt[i]/.32
            offset = int((1-strength)*5)
            # 빈 체력을 다시 밝게 채우지 않고 가장자리만 방전한다.
            rect(x+7-offset,6-offset,2,1,(152,215,238),strength)
            rect(x+18+offset,30+offset,1,2,(73,151,190),strength)
    rect(8,1,9,4,(162,96,58))
    rect(8,1,8,1,(239,185,131))
    rect(1,6,24,32,(9,19,28))
    rect(3,4,20,36,(36,51,63))
    rect(1,7,2,29,(81,113,131))
    rect(3,5,19,1,(139,179,191))
    rect(3,38,20,2,(13,24,33))
    rect(23,7,2,29,(50,69,83))
    rect(4,7,18,30,(7,19,27))
    stock = level.cast_charges
    for slot in range(3):
        y = 9+slot*9
        active = slot >= 3-stock
        color = (0,206,208) if active else (23,48,66)
        rect(5,y+1,16,6,color)
        rect(6,y,14,8,color)
        if active:
            rect(6,y,14,1,(92,241,229))
            if fx.battery_flash and slot in fx.changed_slots:
                rect(6,y+1,14,1,(211,255,247),fx.battery_flash/.28)
        elif slot == 2-stock and level.player.hp:
            progress = max(0.,min(1.,1-level._cast_cooldown/level.hud_recharge_duration))
            fill = int(progress*6)
            if fill:
                rect(6,y+7-fill,14,fill,(28,91,108))
                rect(7,y+7-fill,12,1,(48,131,144),.65+.2*sin(fx.time*tau))
        if not active and fx.battery_flash and slot in fx.changed_slots:
            rect(3,y+2,1,3,(125,195,213),fx.battery_flash/.28)
    if level.player.hp:
        pulse = int(fx.time*24)%134
        rect(25+pulse,35,2,1,(165,133,100),.7)
