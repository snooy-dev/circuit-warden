# 지역별 적 구성과 방 안의 조우 밀도

**할로우 나이트는 지역 전체의 다양한 적을 한 방에 모두 넣지 않는다.** 확인한 일반 방은 적이 있는 경우 2~5종을 사용했고, 같은 종류를 서로 다른 높이와 지형에 반복했다. Circuit Warden에 필요한 것은 지역당 종류 수를 그대로 맞추는 일이 아니라, 통과하면서 요구받는 판단을 바꾸는 일이다. 이 문서는 참고 작품의 관측과 적용 제안을 구분한다.

## 지역 전체의 종류 수

아래 수치는 연결된 위키의 `Enemies` 목록을 직접 계수한 것이다. 보스와 Grimmkin 퀘스트종은 제외하고, 하위 구역은 별도로 표시했다. **무해 생물·소환체·죽일 수 없는 위험물도 목록에 포함되므로 전투 행동의 종류 수와 같지 않다.** 같은 적이 여러 지역에 등장하므로 행들을 합산해서 전체 적 종류 수를 구할 수 없다.

| 지역과 출처 | 명단상 종류 수 | 범위·구체적인 예 |
|---|---:|---|
| [잊혀진 교차로](https://hollowknight.wiki/w/Forgotten_Crossroads) | 19 / 20 | 본구역 19, 선조의 무덤의 Baldur 포함 20. Crawlid·Tiktik·Vengefly·Gruzzer·Aspid 계열·Husk 계열 등을 포함한다. |
| [녹색 거리](https://hollowknight.wiki/w/Greenpath) | 20 / 21 | 본구역 20, Unn 호수의 Aluba 포함 21. Mosscreep·Mosskin·Volatile Mosskin·Fool Eater·Squit·Gulka·Moss Knight 등을 사용한다. |
| [안개 협곡](https://hollowknight.wiki/w/Fog_Canyon) | 4 / 5 | Charged Lumafly·Mossfly·Ooma·Uoma. 무성한 무덤의 Squit 포함 5. |
| [버섯 황무지](https://hollowknight.wiki/w/Fungal_Wastes) | 9 / 11 | 황무지 9, 사마귀 마을의 Mantis Warrior·Mantis Youth 포함 11. 황무지는 Fungoon·Sporg·Shrumal Warrior·Shrumal Ogre 등을 사용한다. |
| [눈물의 도시](https://hollowknight.wiki/w/City_of_Tears) | 15 / 18 / 20 | 본구역 15, 영혼 성소의 Folly·Mistake·Soul Twister 포함 18. 사랑의 탑 보스가 소환하는 Aspid Hunter·Baldur까지 포함하면 20. |
| [수정 봉우리](https://hollowknight.wiki/w/Crystal_Peak) | 8 | Bluggsac·Crystal Crawler·Crystal Hunter·Crystallised Husk·Glimback·Grub Mimic·Husk Miner·Shardmite. |
| [깊은둥지](https://hollowknight.wiki/w/Deepnest) | 13 | Dirtcarver·Carver Hatcher·Corpse Creeper·Deepling·Deephunter·Stalking Devout 등을 포함한다. 야수의 소굴은 같은 종류를 재사용한다. |
| [왕도의 수로](https://hollowknight.wiki/w/Royal_Waterways) | 14 | Belfly·Hwurmp·Pilflip·Flukemon·Flukefey·Flukemunga와 도시 경비 계열 등을 포함한다. Fluke Larva·Bluggsac도 명단에 들어간다. |
| [고대의 분지](https://hollowknight.wiki/w/Ancient_Basin) | 7 | Aspid Hunter·Belfly·Infected Balloon·Lesser Mawlek·Lightseed·Mawlurk·Shadow Creeper. |
| [왕국의 끝자락](https://hollowknight.wiki/w/Kingdom%27s_Edge) | 7 | Belfly·Bluggsac·Boofly·Great Hopper·Hiveling·Hopper·Primal Aspid. 투기장은 제외한다. |
| [여왕의 정원](https://hollowknight.wiki/w/Queen%27s_Gardens) | 12 | Loodle·Mantis Petra·Mantis Traitor·Spiny Husk·Mosscreep 등과 무해한 Aluba·Maskfly를 포함한다. |
| [벌집](https://hollowknight.wiki/w/The_Hive) | 4 | Hiveling·Hive Guardian·Hive Soldier·Husk Hive. |
| [울부짖는 벼랑](https://hollowknight.wiki/w/Howling_Cliffs) | 8 | Baldur·Crawlid·Elder Baldur·Husk Bully·Husk Hornhead·Leaping Husk·Tiktik·Vengefly. |
| [안식의 땅](https://hollowknight.wiki/w/Resting_Grounds) | 4 / 8 | 본구역의 Belfly·Entombed Husk·Great Husk Sentry·Winged Sentry에 푸른 호수의 Bluggsac·Crawlid·Tiktik·Vengefly를 더하면 8. |
| [백색 궁전](https://hollowknight.wiki/w/White_Palace) | 3 | Kingsmould·Royal Retainer·Wingmould. |
| [심연](https://hollowknight.wiki/w/The_Abyss_%28Hollow_Knight%29) | 3 | Shadow Creeper·Sibling·Void Tendrils. |

감염된 교차로의 Furious Vengefly·Slobbering Husk·Volatile Gruzzer·Violent Husk·Lightseed는 기존 구성의 교체·추가군이다. 감염 전후 명단을 합쳐서 동시에 등장하는 종류 수로 해석하면 안 된다. 지역 구분과 하위 구역 포함 여부만 달라도 숫자가 달라진다. [교차로의 상태 변화](https://hollowknight.wiki/w/Infected_Crossroads)

## 설치본의 장면 데이터 정적 조사

설치본의 장면 501개에서 적의 체력 컴포넌트와 출입구를 조사하고 부모의 활성 상태·이동·회전·배율을 반영했다. 아래 12실은 배치 차이를 확인하기 위한 표본이며, 전 지역의 평균이나 무작위 표본이 아니다. 적 수는 **저장 상태에서 활성인 일반 적의 배치 기준점 수**다. 감염 교체군·무해 생물·명백한 전투 웨이브 대기 개체는 합산하지 않는다. 종류 수는 복제 번호를 제거하고 같은 적의 배치명 변형을 묶은 값이다.

| 방 | 일반 적 수 / 종류 | 출입구 X×Y 범위 | 화면 크기 창 안의 최대 기준점 수 |
|---|---:|---:|---:|
| `Crossroads_03` | 7 / 4 | 31×73 | 3 |
| `Crossroads_07` | 17 / 3 | 44×82.5 | 5 |
| `Crossroads_33` | 0 / 0 | 46×39.5 | 0 |
| `Fungus1_01` | 8 / 4 | 171×2.5 | 3 |
| `Fungus1_02` | 2 / 2 | 47×51 | 2 |
| `Fungus1_04` | 0 / 0 | 96×27 | 0 |
| `Fungus1_07` | 5 / 3 | 71×44.5 | 3 |
| `Fungus2_06` | 6 / 2 | 37×150.5 | 3 |
| `Fungus2_15` | 7 / 2 | 54.5×110.5 | 3 |
| `Ruins1_03` | 12 / 5 | 151×60.5 | 3 |
| `Mines_02` | 4 / 2 | 161×32.5 | 2 |
| `Waterways_01` | 14 / 3 | 153×47.5 | 5 |

**출입구 범위는 실제 통과 길이가 아니다.** 단위는 Unity 월드 단위이며, 활성 출입구 좌표의 최대−최소다. 방 경계 크기·걸어야 하는 거리·이동 시간으로 환산하지 않는다. 예를 들어 좌우 출입구의 높이가 비슷해도 내부 경로에는 오르내림과 우회가 있을 수 있다.

**화면 크기 창의 수는 동시 전투 수가 아니다.** 기존 [카메라 조사](hallownest-level-layers.md#1-배포판에서-확인한-장면-구조)의 플레이 카메라 깊이·시야각과 16:9 비율에서 얻은 약 28.8×16.2 단위 사각형을 배치 좌표 위에 이동해 최대치를 계산했다. 카메라 제한, 층간 벽, 가림, 적 이동과 추적, 이벤트 활성화를 반영하지 않는다. 실제 화면에 보이는 수나 한꺼번에 공격하는 수로 제시할 수 없다.

### 수치와 함께 읽어야 할 배치

- `Crossroads_07`은 Crawlid 1·Tiktik 7·Gruzzer 9로 17개지만 3종이다. 기준점은 Y 7.60~87.67에 분산된다. 방 전체 수를 17마리 동시 교전으로 해석하면 잘못이다.
- `Fungus1_01`은 Mosscreep 4·Mosskin 1·Volatile Mosskin 2·Fool Eater 1이다. 별도로 Maskfly 8개가 있어 체력 컴포넌트를 전부 세면 16개로 부풀어 오른다. [Maskfly는 무해한 군집 생물](https://hollowknight.wiki/w/Maskfly)이다.
- `Fungus1_02`는 Squit (28.91, 45.16)과 Volatile Mosskin (27.48, 30.61)을 둔다. 거의 같은 X에서 약 14.55 단위 높이 차이를 둔 두 위협이다. 다른 높이에 놓인 적을 동일 평면의 두 적과 같은 밀도로 취급할 수 없다.
- `Fungus2_15`는 Mantis Youth 4·Mantis Warrior 3이다. 공중과 지상 역할을 2종으로 나누어 반복한다. 사마귀 마을은 보스 격파 뒤 적대 상태도 달라지므로 저장된 배치만으로 모든 진행 상태의 위험을 설명할 수 없다. [사마귀 마을](https://hollowknight.wiki/w/Fungal_Wastes#Sub-area:_Mantis_Village)
- `Ruins1_03`은 Vengefly 2·Leaping Husk 1·Husk Sentry 4·Husk Hornhead 2·Winged Sentry 3이다. 총 12개가 Y 7.95~64.23의 여러 높이에 분산된다.
- `Mines_02`의 내부 배치명은 `Crystal Crawler` 2개와 `Zombie Miner 1` 2개다. 기준점은 (25.51, 4.15), (25.51, 18.96), (132.63, 21.17), (139.84, 3.27)이다. 두 묶음 사이 X 기준 약 107단위에 일반 적 기준점이 없지만, 해당 방에는 컨베이어·결정 위험물 구조가 있다. 내부 배치명은 도감 이름과 일치한다고 가정하지 않는다.
- `Waterways_01`은 Hwurmp 5·Belfly 5·Pilflip 4다. 공중·천장 낙하·지상 역할을 세 종류로 조합한다.
- `Crossroads_33`에는 Cornifer·가시·낙하 위험물 계열이, `Fungus1_04`에는 산성수·위험 재생성 지점 계열이 있다. 일반 적 0개는 위험·목적·이벤트가 없다는 뜻이 아니다.

전역 평균을 제시하지 않는 이유도 있다. 장면에는 무해 생물, 적이 소환할 자식 개체, 전투 시작 전 대기 개체, 감염 전후 대체군이 함께 저장된다. 도시의 한 전투방에는 실제 출입구 범위를 벗어난 약 (200, 200)에 웨이브 개체가 대기한다. 이들을 구분하지 않은 전체 개수는 플레이어가 겪는 밀도와 다르다.

실제 경로를 조작하며 걸은 결과는 포함하지 않았다. 통과 거리·시간, 동시에 반응하는 적 수, 소환체 최대 수, 재방문과 진행 상태별 변화는 미확인이다. 장면 표본의 수치를 모든 방의 적정값이나 권장 난도로 일반화하지 않는다.

## Circuit Warden 적용 제안

아래는 참고 작품에서 측정한 규칙이 아니라 Circuit Warden을 위한 설계 제안이다. 확정된 게임 규칙과 구현 상태는 [게임 설계](../game-design.md)·[현재 진행 상태](../progress.md)가 소유한다.

1. **전원 구역의 역할을 3~5개부터 구분한다.** 지상 접근, 공중 압박, 고정 사격·영역 차단, 순간이동 도착점 견제 등 서로 다른 대응을 요구하게 한다. 기존 적으로 역할을 충족할 수 있는지 먼저 판단하며, 이 수치를 새 적 제작 할당량으로 쓰지 않는다.
2. **한 조우는 1~2개 역할을 명확히 읽히게 만든다.** 단독 소개 → 지형과 결합 → 다른 역할과 혼합 순서로 시험한다. 방 전체에서는 2~4종 조합을 출발점으로 삼되, 보스·휴식·이동 전용 방에 같은 조건을 강제하지 않는다.
3. **적 수를 늘리기 전에 통과 경로를 바꾼다.** 넓은 발판, 좁은 착지 립, 상하 분기, 전하를 향한 접근 방향, 귀환로에서 적의 역할이 달라지는지 본다. 같은 적을 같은 간격으로 길게 반복하면 종류 수가 늘어도 판단은 단조로울 수 있다.
4. **전투 없는 구간에도 목적을 둔다.** 다음 장치의 예고, 위험물 통과, 지름길 발견, 관찰·휴식으로 리듬을 나눈다. 일반 적이 적은 구간을 자동으로 실패로 판정하지 않는다.
5. **구간별로 실제 플레이를 확인한다.** 화면에 보이는 수, 동시에 반응하는 수, 착지 직후 공격 가능한 수, 안전지점 사이의 전투 시간을 따로 기록한다. 순간이동 도착점과 회복 직후에는 피할 수 있는 시간·공간이 있는지 확인한다.

개발진은 단순한 적·이동 규칙을 조합하고, 탐험 중 새로운 적을 만나는 발견을 중시했다고 설명했다. 녹색 거리에서는 비행 적을 유도해 밟으면 아래 경로를 건너뛸 수 있도록 의도적으로 배치했다고도 밝혔다. 적은 길을 막는 대상뿐 아니라 이동 경로를 바꾸는 요소가 될 수 있다. [Team Cherry 인터뷰](https://www.pcgamer.com/how-to-design-a-great-metroidvania-map/)
