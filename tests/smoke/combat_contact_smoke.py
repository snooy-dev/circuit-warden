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
            enemy.state, enemy.state_remaining, enemy.facing = 'recover', 100, facing
            actor.x, actor.y = enemy.x, enemy.hurt_box[3] + 4
            actor._begin_fall()
            actor.velocity_y = -170
            deadline = self.elapsed + 2
            bounces, previous_speed, held = 0, actor.velocity_y, None
            self.screenshot = f'contact-start-{facing}'
            while not actor.grounded:
                assert self.elapsed < deadline, '입력 재접촉 후 착지하지 못했습니다.'
                key = pico.SDLK_d if actor.x < enemy.x else pico.SDLK_a
                if key != held:
                    if held is not None:
                        push_key(held, pico.SDL_KEYUP)
                    push_key(key)
                    held = key
                yield 0
                if previous_speed <= 0 < actor.velocity_y:
                    bounces += 1
                    self.screenshot = f'contact-bounce-{facing}'
                previous_speed = actor.velocity_y
            if held is not None:
                push_key(held, pico.SDL_KEYUP)
            assert bounces == 1 and actor.hp == actor.MAX_HP
            self.results.append(dict(facing=facing, bounces=bounces, grounded=actor.grounded,
                                     hp=actor.hp, position=actor.collision_position))
            self.screenshot = f'contact-land-{facing}'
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
    print('PASS: repeated body contact lands; left/right hit, kill, hurt and downstrike')
