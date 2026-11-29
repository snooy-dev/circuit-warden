"""객체·모드·레벨의 소유와 수명."""

from .collision import CONTACT_EPSILON, CollisionResponse, blocking_contact, overlaps


class GameObject:
    colliders = ()

    def __init__(self):
        self._level = None
        self._id = None
        self._used = False

    @property
    def level(self):
        return self._level

    @property
    def id(self):
        return self._id

    @property
    def collision_position(self):
        return 0, 0

    def on_spawn(self):
        pass

    def on_destroy(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def render_items(self):
        return ()

    def destroy(self):
        if self._level is not None:
            self._level._destroy(self)


class GameMode:
    def __init__(self):
        self._level = None

    @property
    def level(self):
        return self._level

    def on_start(self):
        pass

    def on_event(self, event):
        pass

    def on_update(self, dt):
        pass

    def on_end(self):
        pass


class Level:
    def __init__(self, mode=None):
        if mode is None:
            mode = GameMode()
        if not isinstance(mode, GameMode):
            raise TypeError('GameMode 인스턴스가 필요합니다.')
        if mode.level is not None:
            raise RuntimeError('게임모드는 다른 레벨과 공유할 수 없습니다.')
        self._mode = mode
        mode._level = self
        self._objects = {}
        self._next_id = 1
        self._state = 'closed'
        self._dispatching = False
        self._cleaning = 0
        self._rendering = False

    @property
    def mode(self):
        return self._mode

    @property
    def objects(self):
        return tuple(self._objects.values())

    def get(self, object_id):
        return self._objects.get(object_id)

    def _collision_candidates(self, owner, collider, response, query):
        if owner.level is not self:
            raise ValueError('충돌 조회에는 이 레벨의 객체가 필요합니다.')
        left, bottom, right, top = query
        for obj in self._objects.values():
            if obj is owner or not obj.colliders:
                continue
            x, y = obj.collision_position
            l, b, r, t = left-x, bottom-y, right-x, top-y
            for other in obj.colliders:
                a, d, c, e = other.bounds
                if a > r or c < l or d > t or e < b:
                    continue
                if collider.response_to(other) == response:
                    yield obj, other

    def blocking_contact(self, owner, collider, movement):
        """이동을 막는 첫 접촉 비율(0~1)을 돌려준다."""
        bounds = collider.bounds_at(owner.collision_position)
        l, b, r, t = bounds
        dx, dy = movement
        # 정밀 판정이 허용하는 이동 끝의 수치 오차도 후보에 남긴다.
        epsilon = CONTACT_EPSILON
        query = (l+min(dx, 0)-epsilon, b+min(dy, 0)-epsilon,
                 r+max(dx, 0)+epsilon, t+max(dy, 0)+epsilon)
        first = None
        for obj, other in self._collision_candidates(owner, collider, CollisionResponse.BLOCK, query):
            hit = blocking_contact(bounds, other.bounds_at(obj.collision_position), movement)
            if hit is not None and (first is None or hit < first):
                first = hit
        return first

    def collision_overlaps(self, owner, collider, position=None, *, response=CollisionResponse.OVERLAP):
        """지정 위치에서 양의 면적으로 겹친 (객체, 콜라이더) 쌍을 돌려준다."""
        bounds = collider.bounds_at(owner.collision_position if position is None else position)
        return tuple((obj, other) for obj, other in self._collision_candidates(owner, collider, response, bounds)
                     if overlaps(bounds, other.bounds_at(obj.collision_position)))

    def on_open(self):
        """레벨을 열 때마다 새 객체로 초기 배치를 구성한다."""

    def open(self):
        self._check_rendering()
        if self._state != 'closed' or self._dispatching or self._cleaning:
            raise RuntimeError('현재 단계에서는 레벨을 열 수 없습니다.')
        self._state = 'opening'
        try:
            self.on_open()
            if self._state != 'opening':
                raise RuntimeError('초기 배치 중 레벨이 닫혔습니다.')
            self.mode.on_start()
            if self._state != 'opening':
                raise RuntimeError('모드 시작 중 레벨이 닫혔습니다.')
            self._state = 'open'
        except BaseException as error:
            try:
                self.close()
            except BaseException as cleanup_error:
                raise BaseExceptionGroup('레벨 초기화와 정리 실패',
                                         [error, cleanup_error]) from None
            raise

    def spawn(self, obj):
        self._check_rendering()
        if not isinstance(obj, GameObject):
            raise TypeError('GameObject 인스턴스가 필요합니다.')
        if self._state not in ('opening', 'open') or self._cleaning:
            raise RuntimeError('현재 단계에서는 객체를 등록할 수 없습니다.')
        if obj._used:
            raise RuntimeError('한 번 등록한 객체는 다시 등록할 수 없습니다.')
        obj._used = True
        obj._level = self
        obj._id = self._next_id
        self._next_id += 1
        self._objects[obj.id] = obj
        try:
            obj.on_spawn()
        except BaseException as error:
            try:
                obj.destroy()
            except BaseException as cleanup_error:
                raise BaseExceptionGroup('객체 초기화와 정리 실패',
                                         [error, cleanup_error]) from None
            raise
        return obj

    def _destroy(self, obj):
        self._check_rendering()
        if obj.level is not self or self._objects.get(obj.id) is not obj:
            return
        del self._objects[obj.id]
        obj._level = None
        self._cleaning += 1
        try:
            obj.on_destroy()
        finally:
            self._cleaning -= 1

    def handle_event(self, event):
        self._dispatch('on_event', 'handle_event', event)

    def update(self, dt):
        self._dispatch('on_update', 'update', dt)

    def _dispatch(self, mode_method, object_method, value):
        self._check_rendering()
        if self._dispatching:
            raise RuntimeError('입력/업데이트 전달에 재진입할 수 없습니다.')
        if self._state != 'open':
            return
        snapshot = self.objects
        self._dispatching = True
        try:
            self._dispatch_snapshot(mode_method, object_method, value, snapshot)
        finally:
            snapshot = ()
            self._dispatching = False

    def _dispatch_snapshot(self, mode_method, object_method, value, snapshot):
        try:
            if self._state != 'open':
                return
            getattr(self.mode, mode_method)(value)
            for obj in snapshot:
                if obj.level is self:
                    getattr(obj, object_method)(value)
        finally:
            # 보관된 예외의 traceback에도 전체 순회 목록을 남기지 않는다.
            snapshot = ()

    def close(self):
        self._check_rendering()
        if self._state in ('closed', 'closing'):
            return
        self._state = 'closing'
        errors = []
        try:
            try:
                self.mode.on_end()
            except BaseException as error:
                errors.append(error)
            snapshot = self.objects
            try:
                for obj in snapshot:
                    try:
                        obj.destroy()
                    except BaseException as error:
                        errors.append(error)
            finally:
                snapshot = ()
        finally:
            self._state = 'closed'
        if len(errors) == 1:
            raise errors[0]
        if errors:
            raise BaseExceptionGroup('레벨 정리 실패', errors)

    def _check_rendering(self):
        if self._rendering:
            raise RuntimeError('렌더링 중에는 레벨 수명·객체·전달을 변경할 수 없습니다.')
