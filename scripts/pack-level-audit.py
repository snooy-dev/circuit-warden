"""새 환경 원화를 비례 축소·알파 패킹한다. 원화와 기존 사용본은 보존한다."""

from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'art/levels/full-audit-v4/source'
DEST = ROOT / 'assets/levels/environment'
PROMPT_SUMMARIES = {
    'rear-panel': '무광 청회색 흑연 판금, 기울어진 상단, 소수의 세로 홈과 볼트, 얇은 먼지. 낮은 대비와 완전한 외곽.',
    'equipment-plinth': 'PSU 부품을 받치는 연속된 판금 몸체와 상단 레일. 매달린 짧은 다리 없이 접지 가능한 구조.',
    'intake-frame': '열린 원형 구멍과 완전한 하단 받침, 체결 볼트가 있는 무광 청회색 팬 하우징. 날개는 제외.',
    'intake-rotor': '중앙 모터에 연결된 완전한 일곱 팬 날개. 정면 직교, 무광 흑연색, 가장자리 잘림 없는 여백.',
    'shutter': '좁고 긴 흑연색 PSU 정비 셔터, 작은 앰버 표시등, 무광 판금과 소량의 먼지.',
    'passage-mouth': '상하 플랜지와 오른쪽 세로 지지부가 이어진 완전한 PSU 통로 테두리. 투명 여백과 잘리지 않은 상단.',
    'far-training': '대기전원 회로의 3:1 원경. 아래쪽 작은 PSU 부품 열, 위쪽 넓은 청회색 공기층, 좁은 명암 범위.',
    'corner-cables': '정확히 두 가닥의 매우 굵은 흑연색 케이블. 중앙 새들 체결부, 희박한 먼지, 양끝은 케이스 뒤로 이어지는 구도.',
    'harness': '완만하게 휜 두 굵은 수평 배선, 양끝 소켓, 중앙 고정 클램프, 완전한 레일 받침. 잘린 전선 끝 금지.',
}


def main():
    for folder in ('components', 'structure', 'backgrounds', 'provenance'):
        (DEST / folder).mkdir(parents=True, exist_ok=True)
    records = []
    for name, width in (('rear-panel', 700), ('equipment-plinth', 640),
                        ('intake-frame', 380), ('intake-rotor', 380),
                        ('shutter', 92), ('passage-mouth', 256), ('far-training', 2160),
                        ('corner-cables', 1280), ('harness', 700)):
        source = SOURCE / (name + '.png')
        image = Image.open(source).convert('RGBA')
        if name == 'corner-cables':
            # 윗변·왼변의 케이블은 케이스 뒤로 이어지는 자르기이며 빈 우하단도 보존한다.
            box = (0, 0, image.width, image.height)
        elif name == 'intake-rotor':
            # 생성 원화에서 직접 확인한 모터 중심을 회전 피벗으로 보존한다.
            center = (619, 617)
            radius = 580
            box = (center[0]-radius, center[1]-radius,
                   center[0]+radius, center[1]+radius)
        else:
            box = image.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()
        image = image.crop(box)
        image = image.resize((width, round(image.height*width/image.width)), Image.Resampling.LANCZOS)
        # 논리 픽셀의 외곽만 이진화한다. 원화의 색이나 내부 무늬는 다시 그리지 않는다.
        image.putalpha(image.getchannel('A').point(lambda a: 255 if a >= 128 else 0))
        folder = ('backgrounds' if name.startswith('far-') else 'structure'
                  if name in ('rear-panel', 'equipment-plinth', 'shutter', 'passage-mouth')
                  else 'components')
        path = DEST / folder / (name + '.png')
        image.save(path, optimize=True)
        records.append({'id': name, 'art_source': 'host_image', 'route': 'image_gen',
                        'prompt_summary': PROMPT_SUMMARIES[name],
                        'source': str(source.relative_to(ROOT)).replace('\\', '/'),
                        'source_sha256': sha256(source.read_bytes()).hexdigest(),
                        'source_box': box, 'size': image.size,
                        'sha256': sha256(path.read_bytes()).hexdigest()})
    (DEST/'provenance/assemblies.json').write_text(json.dumps({
        'prompt_note': 'prompt_summary는 제작 지시의 한국어 요약이며 원문 전사가 아니다. 공통 기준은 승인 시안의 무광 청회색 PSU 미술이다.',
        'packing': '원화의 알파 경계로 잘라 비례 축소. 회전자는 모터 중심 정렬. 런타임 외곽 알파 이진화.',
        'assets': records}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(records, ensure_ascii=False))


if __name__ == '__main__':
    main()
