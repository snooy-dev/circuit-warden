"""이동면의 뒤에서 같은 좌표에 체결되는 실장 부품."""


# 이 방의 턱은 실제 기계 원화 위에 물린다. 카메라가 움직여도 체결점이 유지된다.
MOUNTED_BAYS = {
    ('power', 'intake'), ('power', 'gauge'), ('power', 'core'), ('power', 'braid'),
    ('power', 'balcony'), ('power', 'porcelain'), ('power', 'breaker'),
    ('power', 'spindle'), ('power', 'kiln'), ('power', 'earth'),
    ('cooling', 'C06'),
}
