"""Qt local-only model discovery and routing for the GENESIS FINAL build."""
import threading
from pathlib import Path
from PyQt6.QtCore import QObject, QTimer, pyqtProperty, pyqtSignal, pyqtSlot
from genesis.backend_routing import Route, choose_route, normalize_endpoint, use_route


_REMOTE_IDENTITY_MODELS = {
    "reactor_inswapper": "inswapper_128.onnx",
    "reactor_reswapper": "reswapper_256.onnx",
    "reactor_hyperswap": "hyperswap_1a_256.onnx",
}


def local_identity_engines(info: dict) -> list[str]:
    """Return only identity engines advertised by the live ReActor node schema.

    Fail closed when ReActor is absent or its swap-model choices are not exposed.
    This keeps configured identity routes visible without claiming unavailable
    custom nodes or weights are usable on the current pod.
    """
    # Generation Stage 3 and manual Person A correction use the options-based
    # ReActor graph, not the legacy ReActorFaceSwap node. Advertise readiness
    # only when the exact nodes required by that graph are present.
    required_nodes = ("ReActorFaceSwapOpt", "ReActorOptions", "LoadImage", "SaveImage")
    if not all(name in info for name in required_nodes):
        return []
    node = info["ReActorFaceSwapOpt"] or {}
    inputs = node.get("input") or {}
    values: set[str] = set()
    for group in ("required", "optional"):
        spec = (inputs.get(group) or {}).get("swap_model")
        if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], (list, tuple)):
            values.update(str(value) for value in spec[0] if value)
    available = {Path(value).name.casefold() for value in values}
    return [engine for engine, filename in _REMOTE_IDENTITY_MODELS.items()
            if filename.casefold() in available]


class BackendBridge(QObject):
    changed = pyqtSignal()
    profilesReady = pyqtSignal(object)
    statusReady = pyqtSignal(object)
    _received = pyqtSignal(object)

    def __init__(self, generation, parent=None):
        super().__init__(parent)
        self.generation = generation
        # GENESIS FINAL runs local-only. Remote endpoints and saved RunPod
        # settings are deliberately ignored until remote routing is re-enabled.
        self._mode = 'LOCAL'
        self._endpoint = ''
        self._message = 'Local ComfyUI only · NVIDIA CUDA validation pending'
        self._local = []
        self._remote = []
        self._local_status = {'ready': False, 'comfyOnline': False, 'remote': False}
        self._remote_status = {'ready': False, 'comfyOnline': False, 'remote': True}
        self._running = False
        # Remote connection methods remain inert for compatibility with old QML.
        self._connected = False
        self._local_safe = False
        self._revision = 0
        self._received.connect(self._accept)
        self.timer = QTimer(self)
        self.timer.setInterval(30000)
        self.timer.timeout.connect(self.refresh)
        generation.busyChanged.connect(self._publish)

    @pyqtProperty(str, notify=changed)
    def mode(self): return self._mode

    @pyqtProperty(str, notify=changed)
    def endpoint(self): return self._endpoint

    @pyqtProperty(str, notify=changed)
    def message(self): return self._message

    @pyqtProperty(bool, notify=changed)
    def checking(self): return self._running

    @pyqtProperty(bool, notify=changed)
    def connected(self): return self._connected

    @pyqtSlot(str)
    def setMode(self, mode):
        if self.generation.busy:
            return
        self._mode = 'LOCAL'
        if mode != 'LOCAL':
            self._message = 'Only the local ComfyUI backend is enabled in GENESIS FINAL.'
        self._publish()
        self.changed.emit()

    @pyqtSlot(str)
    def prepareModelRoute(self, model):
        """Keep selection on the local inventory; unavailable models stay blocked."""
        if self.generation.busy or not model:
            return
        local_runnable = {p['model'] for p in self._local if p.get('runnable')}
        if model not in local_runnable:
            self._message = 'Selected model is not available in the local ComfyUI catalog.'
            self.changed.emit()

    @pyqtSlot(str)
    def setEndpoint(self, value):
        if not self.generation.busy:
            self._endpoint = ''
            self._connected = False
            self._message = 'Remote backend configuration is disabled in GENESIS FINAL.'
            self.changed.emit()

    @pyqtSlot()
    def connectRemote(self):
        self._connected = False
        self._endpoint = ''
        self._message = 'Remote backend connections are disabled in GENESIS FINAL.'
        self.changed.emit()

    @pyqtSlot()
    def disconnectRemote(self):
        self._connected = False
        self._endpoint = ''
        self.timer.stop()
        self._remote = []
        self._remote_status = {'ready': False, 'comfyOnline': False, 'remote': True}
        self._message = 'Local ComfyUI only · no remote polling'
        self._publish()

    def start(self):
        self._mode = 'LOCAL'
        self._endpoint = ''
        self._connected = False
        self.refresh()

    @pyqtSlot()
    def refresh(self):
        if self._running:
            return
        self._running = True
        self.changed.emit()
        threading.Thread(target=self._probe, args=(self._revision, ''), daemon=True).start()

    def _probe(self, revision, endpoint):
        import qt_cockpit as cockpit
        result = {'revision': revision}
        try:
            with use_route(Route('LOCAL', '')):
                result['local'] = cockpit.load_generation_profiles()
                result['local_status'] = cockpit.load_runtime_status()
                result['local_safe'] = bool(cockpit.integrations.gpu_kernel_preflight()[0])
                status = result['local_status']
                status['identityEngines'] = []
                status['identityReady'] = False
                if status.get('ready'):
                    # A connected backend must confirm its pose graph. Keep
                    # filesystem discovery for explicit LOCAL cold starts.
                    for row in result['local']:
                        row['upscaleReady'] = False
                        row['outputUpscaleReady'] = False
                        if row['model'] in cockpit.REMOTE_SDXL_MODELS:
                            row['poseReady'] = False
                    try:
                        client = cockpit.workflow_lab.ComfyClient(
                            cockpit.workflow_lab.COMFY_URL, timeout=8)
                        info = client.object_info()
                        pose_models = cockpit._remote_choice_values(info, ("ControlNetLoader",), "control_net_name")
                        upscale_ready, output_upscale_ready = cockpit.upscale_catalog_readiness(info)
                        for row in result['local']:
                            row['upscaleReady'] = upscale_ready
                            row['outputUpscaleReady'] = output_upscale_ready
                            if row['model'] in cockpit.REMOTE_SDXL_MODELS:
                                row['poseReady'] = bool(row.get('ready') and
                                    cockpit.REMOTE_SDXL_POSE_CONTROLNET in pose_models and
                                    all(node in info for node in ("LoadImage", "ImageScale", "ControlNetApplyAdvanced")))
                        engines = local_identity_engines(info)
                        status['identityEngines'] = engines
                        status['identityReady'] = bool(engines)
                    except Exception as exc:
                        # A failed identity probe must not hide working generators.
                        status['identityError'] = str(exc)
        except Exception:
            result['local'] = []
            result['local_status'] = {'ready': False, 'comfyOnline': False, 'remote': False}
            result['local_safe'] = False
        result['remote'] = []
        result['remote_status'] = {'ready': False, 'comfyOnline': False, 'remote': True}
        self._received.emit(result)

    @pyqtSlot(object)
    def _accept(self, result):
        self._running = False
        if result['revision'] != self._revision:
            self.refresh()
            return
        self._local, self._remote = result['local'], result['remote']
        self._local_safe = result['local_safe']
        self._local_status, self._remote_status = result['local_status'], result['remote_status']
        self._publish()

    def resolve_operation(self, operation):
        """Capture a local destination; workers validate exact workflow assets."""
        if operation not in {'face_swap', 'edit', 'inpaint', 'upscale'}:
            raise ValueError('Unsupported routed operation: ' + operation)
        # Identity photographs/crops for manual and Stage 3 face swapping
        # never leave the local machine, regardless of selected Create mode.
        if operation == 'face_swap':
            if self._local_safe and self._local_status.get('ready'):
                return Route('LOCAL', '')
            raise ValueError('Face swapping requires a safe local ComfyUI with ReActor.')
        if self._local_safe and self._local_status.get('ready'):
            return Route('LOCAL', '')
        raise ValueError('Local ComfyUI is not ready or the GPU safety check is blocking this operation.')

    def _safe_local_model(self, model):
        import qt_cockpit as cockpit
        return self._local_safe and model in cockpit.LOCAL_SAFE_CREATE_MODELS

    def resolve(self, model):
        return choose_route('LOCAL', model,
            {p['model'] for p in self._local if p.get('runnable')},
            set(), self._local_status.get('ready', False), False,
            '', local_safe=BackendBridge._safe_local_model(self, model))

    @pyqtSlot()
    def _publish(self):
        if self.generation.busy:
            return
        # Local-only build: publish installed local rows only. Configured
        # remote-only profiles are deliberately omitted from model selection.
        sources = [row for row in self._local if row.get('ready')]
        models = list(dict.fromkeys(row['model'] for row in sources))
        rows = []
        for model in models:
            candidates = [row for row in sources if row['model'] == model]
            source = candidates[0]
            try:
                route = self.resolve(model)
                row = dict(source, destination=route.destination, routeReady=True, selectable=True)
            except ValueError as exc:
                installed = bool(source.get('ready'))
                destination = 'INSTALLED · GPU BLOCKED' if installed else 'UNAVAILABLE'
                note = source.get('note') or str(exc)
                row = dict(
                    source,
                    runnable=False,
                    routeReady=False,
                    selectable=False,
                    destination=destination,
                    note=note,
                )
            if not row['label'].endswith(' · ' + row['destination']):
                row['label'] += ' · ' + row['destination']
            rows.append(row)
        self.profilesReady.emit(rows)
        local = ('ready' if self._local_safe else 'safety blocked') if self._local_status.get('ready') else 'offline'
        self._message = f'Local {local} · remote routing disabled'
        status = dict(self._local_status)
        # Only locally probed ReActor engines are eligible for Stage 3.
        status['generationIdentityEngines'] = list(status.get('identityEngines') or [])
        local_engines = (self._local_status.get('identityEngines') or []) if (
            self._local_safe and self._local_status.get('ready')) else []
        status['identityEngines'] = list(local_engines)
        status['identityReady'] = bool(local_engines)
        status['routingSummary'] = self._message
        self.statusReady.emit(status)
        self.changed.emit()
