"""실제 SDL 이동 입력으로 상단 반복 접촉 후 착지와 기존 전투를 확인한다."""
import argparse
import json
from pathlib import Path

import pico2d.pico2d as pico

from engine import Engine
from game.scene import DEFAULT_SIZE
from tests.smoke.character_smoke import push_key
from tests.smoke.combat_impact_smoke import ImpactSmoke


class ContactSmoke(ImpactSmoke):
    def exercise(self):
        self.results = []
        for facing in (-1, 1):
            self.prepare()
            actor, enemy = self.character, self.level.enemy
            enemy.x = facing * 220
            enemy.facing = -facing
            key = pico.SDLK_d if facing > 0 else pico.SDLK_a
            push_key(pico.SDLK_SPACE)
            push_key(key)
            started = self.elapsed
            yield from self.wait_until(lambda: actor.velocity_y > 0)
            previous_speed, previous_hp = actor.velocity_y, actor.hp
            free_bounces = 0
            released = False
            self.screenshot = f'contact-jump-{facing}'
            while not actor.grounded:
                assert self.elapsed - started < 3, '점프 후 한쪽 이동 키 유지로 착지하지 못했습니다.'
                if not released and self.elapsed - started >= .8:
                    push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
                    released = True
                yield 0
                if previous_speed <= 0 < actor.velocity_y and actor.state != 'hurt':
                    free_bounces += 1
                if actor.hp < previous_hp:
                    self.screenshot = f'contact-hurt-{facing}'
                previous_speed, previous_hp = actor.velocity_y, actor.hp
            push_key(key, pico.SDL_KEYUP)
            push_key(pico.SDLK_SPACE, pico.SDL_KEYUP)
            assert free_bounces == 0 and actor.hp > 0
            self.results.append(dict(facing=facing, free_bounces=free_bounces,
                                     grounded=actor.grounded, hp=actor.hp,
                                     duration=self.elapsed-started, position=actor.collision_position))
            self.screenshot = f'contact-land-{facing}'
            yield .1

        self.prepare()
        actor, enemy = self.character, self.level.enemy
        enemy.state, enemy.state_remaining = 'recover', 10
        actor.x, actor.y = enemy.x, enemy.hurt_box[3] + 4
        actor.invulnerability_remaining = 2
        actor._begin_fall()
        actor.velocity_y = -170
        while not actor.grounded:
            yield 0
            assert actor.velocity_y <= 0 and actor.hp == actor.MAX_HP
        self.screenshot = 'protected-fall-through-body'
        yield .1
        yield from super().exercise()
        (self.output_dir / 'summary.json').write_text(json.dumps(self.results), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = ContactSmoke(args.output_dir)
    Engine(*DEFAULT_SIZE).run(scene)
    assert scene.passed
    print('PASS: held movement after jump lands without body bounce; left/right hit, kill, hurt and downstrike')
