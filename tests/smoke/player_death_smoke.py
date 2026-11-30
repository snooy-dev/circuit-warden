"""실제 SDL 루프의 치명타·암전·장면 교체·복귀 입력을 확인한다."""
import argparse
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.player_death import DEATH_SECONDS
from game.region_scene import RegionScene
from game.scene import CharacterScene
from game.service_passage import ServiceRun
from tests.smoke.character_smoke import push_key
from tests.smoke.layered_environment_smoke import read_frame


class DeathSmokeEngine(Engine):
    def __init__(self, size, area, output, *, menu_restart=False):
        super().__init__(*size)
        self.area, self.output = area, output
        self.tag = f'{area}-{size[0]}'
        self.passed = False
        self.menu_restart = menu_restart
        self.captured = set()
        self.refs = []

    def watch(self, scene, *, fresh=False):
        enter, update, draw = scene.enter, scene.update, scene.draw
        elapsed = 0.
        started = False
        paused_at = None
        moved_at = None
        origin = None

        def watched_enter(engine):
            enter(engine)
            self.refs.extend(clip.frames[0].image for clip in scene.character.clips.values())
            if fresh:
                assert scene.service_run == ServiceRun()
                assert scene.level.power_supply and scene.opening is None
                assert scene.character.hp == 5 and scene.level.cast_charges == 3
                assert scene.character.collision_position == scene.level.layout.player_start
                assert not scene.character.induction_jump
                assert all(enemy.hp == enemy.MAX_HP for enemy in scene.level.enemies)
            elif scene.level.power_entry_effect is not None:
                scene.level.finish_power_entry()

        def watched_update(dt):
            nonlocal elapsed, started, paused_at, moved_at, origin
            elapsed += dt
            assert elapsed < 8, (self.tag, 'timeout')
            if not fresh and not started and elapsed > .1:
                started = True
                actor = scene.character
                actor.hp = 1
                actor.induction_jump = True
                scene.service_run.completed = True
                scene.level.cast_charge()
                scene.level.mode.pending_charge = scene.level.charges[0]
                if self.area == 'cooling':
                    scene.level.enter_room('C04')
                    pit = scene.level.pits.rooms['C04'][0]
                    actor.x, actor.y = (pit['left'] + pit['right']) / 2, pit['bottom'] - 1
                else:
                    # 실제 몸통 접촉 판정으로 치명타를 발생시킨다.
                    enemy = scene.level.enemies[0]
                    enemy.x, enemy.y = actor.x, actor.y
                    enemy.home_x = actor.x
                    if scene.level.power_supply:
                        enemy.room = scene.level.layout._visible_room()
                    enemy.state, enemy.state_remaining = 'recover', 10
                    enemy.x_limits = (actor.x - 100, actor.x + 100)
                push_key(pico.SDLK_d)
            if scene.death is not None and paused_at is None and scene.death.elapsed > .2:
                push_key(pico.SDLK_ESCAPE)
                paused_at = elapsed
                push_key(pico.SDLK_r)
                push_key(pico.SDLK_j)
            if paused_at is not None and scene.pause_menu.visible:
                frozen = scene.death.elapsed
                update(dt)
                assert scene.death.elapsed == frozen
                if elapsed - paused_at > .18:
                    if self.menu_restart:
                        push_key(pico.SDLK_DOWN)
                        push_key(pico.SDLK_RETURN)
                    else:
                        push_key(pico.SDLK_ESCAPE)
            else:
                update(dt)
            if scene.death is not None:
                assert not scene.character.hp
                assert not (scene.map_open or scene.character.pressed)
                assert not scene.level.skill_charges
                assert scene.level.mode.pending_charge is None
                assert scene.level.mode.teleport_link is None
            if fresh and not scene.respawn_fade:
                if moved_at is None:
                    moved_at, origin = elapsed, scene.character.x
                    push_key(pico.SDLK_d)
                elif elapsed - moved_at > .12:
                    assert scene.character.x > origin
                    push_key(pico.SDLK_d, pico.SDL_KEYUP)
                    self.passed = True
                    self.stop()

        def watched_draw():
            draw()
            name = None
            if fresh and not scene.respawn_fade:
                name = 'respawn'
            elif scene.death is not None:
                age = scene.death.elapsed
                name = ('flash' if age < .1 else 'discharge' if .2 < age < .35
                        else 'fade' if .85 < age < 1. else 'black' if age >= 1.2 else None)
            if name and name not in self.captured:
                self.captured.add(name)
                read_frame(self.output_size, self.output / f'{self.tag}-{name}.png')

        scene.enter, scene.update, scene.draw = watched_enter, watched_update, watched_draw
        return scene

    def change_scene(self, scene):
        assert isinstance(scene, CharacterScene) and scene.respawning
        assert self._scene.death.elapsed == DEATH_SECONDS
        assert self._scene.death.blackout == 1
        super().change_scene(self.watch(scene, fresh=True))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--menu-restart', action='store_true')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for size in (((1024, 720),) if args.menu_restart else ((1280, 720), (1024, 720))):
        for area in (('storage',) if args.menu_restart else ('training', 'power', 'storage', 'cooling')):
            scene = (RegionScene(area) if area in ('storage', 'cooling')
                     else CharacterScene(power_supply=area == 'power'))
            engine = DeathSmokeEngine(size, area, args.output_dir, menu_restart=args.menu_restart)
            engine.run(engine.watch(scene))
            assert engine.passed, engine.tag
            assert all(ref.closed for ref in engine.refs), engine.tag
            print('PASS:', engine.tag, 'death / pause / reset / respawn / movement / cleanup', flush=True)


if __name__ == '__main__':
    main()
