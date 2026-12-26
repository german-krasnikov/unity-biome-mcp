# Generated from dsl/tools.biome
# source-sha256=1715f106ce02c71711a777f6436dbb731687355ad8614c6d04faac1fbf01cfeb
# Edit the source, then run biome generate.

from .. import _catalog_runtime as rt
from .._common import bind

Any = rt.ANY
ostr = str | None
oint = int | None
ofloat = float | None
obool = bool | None

_send = None
_args = None
tools = rt.ToolSet()


def register(mcp, send, args):
    bind(globals(), send, args)
    tools.validate_public_catalog()
    tools.install(mcp)


tools.expect('alias_status', 'RO', "Check alias table health: loaded/empty/stale, sources, and total alias count.", (
))


@tools.provide
async def alias_status(
) -> str:
    ("Check alias table health: loaded/empty/stale, sources, and total alias count."
    )
    return await _send('alias_status', _args(
    ))


tools.expect('analyze_lod_culling', 'RO', "LOD group coverage + occlusion culling analysis.", (
    ('focus', ostr, None),
))


@tools.provide
async def analyze_lod_culling(
    focus: ostr = None,
) -> str:
    ("LOD group coverage + occlusion culling analysis."
     "\n    focus: lod|culling|occlusion|null=all."
    )
    return await _send('analyze_lod_culling', _args(
        focus=rt.w_ostr(focus),
    ))


tools.expect('animation', 'RW', "Animate GameObject properties via AnimationClip. Use when you need to read or author keyframe animation on a specific object (not an Animator state machine — use `animator` for that, not this).", (
    ('action', str),
    ('path', str),
    ('clip', ostr, None),
    ('clip_name', ostr, None),
    ('property', ostr, None),
    ('keys', ostr, None),
    ('time', ofloat, None),
    ('component_type', ostr, None),
    ('binding_path', ostr, None),
    ('tangent', ostr, None),
    ('function_name', ostr, None),
    ('int_param', oint, None),
    ('float_param', ofloat, None),
    ('string_param', ostr, None),
    ('compact', bool, False),
))
tools.actions('animation', (
    ('get', "list clips/keys"),
    ('create', "new AnimationClip on object"),
    ('edit', "add/replace keyframes"),
    ('add_key', ""),
    ('remove_key', ""),
    ('remove_curve', ""),
    ('set_keys', ""),
    ('set_loop', ""),
    ('set_wrap', "keys='loop'|'once'|'pingpong'|'clamp'"),
    ('set_framerate', "keys='30'"),
    ('preview', "scrub to time"),
    ('get_clip_path', "returns asset path"),
    ('get_events', ""),
    ('add_event', "function_name: method name; int_param/float_param/string_param: event parameters"),
    ('remove_event', ""),
))


@tools.provide
async def animation(
    action: str,
    path: str,
    clip: ostr = None,
    clip_name: ostr = None,
    property: ostr = None,
    keys: ostr = None,
    time: ofloat = None,
    component_type: ostr = None,
    binding_path: ostr = None,
    tangent: ostr = None,
    function_name: ostr = None,
    int_param: oint = None,
    float_param: ofloat = None,
    string_param: ostr = None,
    compact: bool = False,
) -> str:
    ("Animate GameObject properties via AnimationClip. Use when you need to read or author keyframe animation on a specific object (not an Animator state machine — use `animator` for that, not this)."
     "\n    add_key/remove_key/remove_curve/set_keys/set_loop are the same edit."
     "\n    clip=clip name, keys='t:0 v:(0,0,0); t:1 v:(0,2,0)', property=e.g. localPosition.x."
     "\n    component_type: Unity component to animate (default: Transform). Examples: Light, Camera, Rigidbody."
     "\n    binding_path: sub-object path for EditorCurveBinding (e.g. 'Head/Jaw'). Default '' = root."
     "\n    tangent: tangent mode for keyframes: auto (default) | smooth | linear | constant."
    )
    return await _send('animation', _args(
        action=rt.w_str(action),
        path=rt.w_str(path),
        clip=rt.w_ostr(clip),
        clip_name=rt.w_ostr(clip_name),
        property=rt.w_ostr(property),
        keys=rt.w_ostr(keys),
        time=rt.w_ofloat(time, raw=True),
        component_type=rt.w_ostr(component_type),
        binding_path=rt.w_ostr(binding_path),
        tangent=rt.w_ostr(tangent),
        function_name=rt.w_ostr(function_name),
        int_param=rt.w_oint(int_param, raw=True),
        float_param=rt.w_ofloat(float_param, raw=True),
        string_param=rt.w_ostr(string_param),
        compact=rt.w_bool(compact, False),
    ))


tools.expect('animator', 'RW', "Animator Controller — state machine. Modifies animator assets. No confirmation required. (use `animation` for keyframe clips, `timeline` for cinematics).", (
    ('action', str),
    ('path', str),
    ('state', ostr, None),
    ('states', ostr, None),
    ('params', ostr, None),
    ('source', ostr, None),
    ('target', ostr, None),
    ('conditions', ostr, None),
    ('duration', ofloat, None),
    ('exit_time', ofloat, None),
    ('has_exit_time', obool, None),
    ('type', ostr, None),
    ('name', ostr, None),
    ('blend_type', ostr, None),
    ('param', ostr, None),
    ('param_y', ostr, None),
    ('children', ostr, None),
    ('edit_action', ostr, None),
    ('layer', Any, None),
    ('weight', ofloat, None),
    ('blending', ostr, None),
    ('value', ostr, None),
    ('avatar_path', ostr, None),
))
tools.actions('animator', (
    ('get', ""),
    ('add_param', ""),
    ('add_state', ""),
    ('add_transition', ""),
    ('set_default', ""),
    ('remove', ""),
    ('add_blend_tree', ""),
    ('edit_blend_tree', ""),
    ('get_blend_tree', ""),
    ('add_layer', ""),
    ('remove_layer', ""),
    ('rename_layer', ""),
    ('set_layer_weight', ""),
    ('set_layer_blending', ""),
    ('set_state_speed', "value = speed multiplier"),
    ('update_transition', ""),
    ('set_avatar', "avatar_path = asset path"),
    ('rename_state', ""),
    ('rename_param', ""),
))


@tools.provide
async def animator(
    action: str,
    path: str,
    state: ostr = None,
    states: ostr = None,
    params: ostr = None,
    source: ostr = None,
    target: ostr = None,
    conditions: ostr = None,
    duration: ofloat = None,
    exit_time: ofloat = None,
    has_exit_time: obool = None,
    type: ostr = None,
    name: ostr = None,
    blend_type: ostr = None,
    param: ostr = None,
    param_y: ostr = None,
    children: ostr = None,
    edit_action: ostr = None,
    layer: Any = None,
    weight: ofloat = None,
    blending: ostr = None,
    value: ostr = None,
    avatar_path: ostr = None,
) -> str:
    ("Animator Controller — state machine. Modifies animator assets. No confirmation required. (use `animation` for keyframe clips, `timeline` for cinematics)."
     "\n    params='Speed:float:0; Jump:trigger'. states='Idle:Idle.anim; Walk'."
     "\n    conditions='Speed>0.1; IsGrounded'. source/target=state names (*=AnyState)."
     "\n    blend_type: 1d|2d_simple|2d_freeform|2d_cartesian|direct."
     "\n    param/param_y: blend parameters (auto-created as float if missing)."
     "\n    children: '(1D) Idle:0; Walk:0.5; Run:1' or '(2D) Idle:0,0; Walk:0,1'."
     "\n    edit_action: add_child|remove_child|set_thresholds|set_param|set_type."
     "\n    layer: layer index (int) for add_state/add_transition/set_default, or name/index string for CRUD ops."
     "\n    weight: defaultWeight for add_layer/set_layer_weight (0.0–1.0)."
     "\n    blending: Override|Additive for add_layer/set_layer_blending."
    )
    return await _send('animator', _args(
        action=rt.w_str(action),
        path=rt.w_str(path),
        state=rt.w_ostr(state),
        states=rt.w_ostr(states),
        params=rt.w_ostr(params),
        source=rt.w_ostr(source),
        target=rt.w_ostr(target),
        conditions=rt.w_ostr(conditions),
        duration=rt.w_ofloat(duration),
        exit_time=rt.w_ofloat(exit_time),
        has_exit_time=rt.w_obool(has_exit_time),
        type=rt.w_ostr(type),
        name=rt.w_ostr(name),
        blend_type=rt.w_ostr(blend_type),
        param=rt.w_ostr(param),
        param_y=rt.w_ostr(param_y),
        children=rt.w_ostr(children),
        edit_action=rt.w_ostr(edit_action),
        layer=rt.w_Any(layer),
        weight=rt.w_ofloat(weight),
        blending=rt.w_ostr(blending),
        value=rt.w_ostr(value),
        avatar_path=rt.w_ostr(avatar_path),
    ))


tools.expect('animator_intent', 'RW', "Convert NL intent to Unity Animator Controller setup via DSL.", (
    ('target', str),
    ('intent', str),
    ('dry_run', bool, False),
))
tools.expect_body('animator_intent', 'animator_intent_tool')


@tools.provide
async def animator_intent(
    target: str,
    intent: str,
    dry_run: bool = False,
) -> str:
    ("Convert NL intent to Unity Animator Controller setup via DSL."
     "\n    dry_run=True returns the batch plan without executing it."
    )
    from .. import animator_intent_tool as _biome_body_mod
    return await _biome_body_mod._animator_intent_body(
        target=target,
        intent=intent,
        dry_run=dry_run,
    )


tools.expect('apply_scene_change', 'RW', "Execute scene mutations with atomic apply, post-verify, and optional save.", (
    ('plan_id', str),
    ('commands', str),
    ('verify', bool, True),
    ('save', bool, True),
))
tools.expect_body('apply_scene_change', 'transaction')


@tools.provide
async def apply_scene_change(
    plan_id: str,
    commands: str,
    verify: bool = True,
    save: bool = True,
) -> str:
    ("Execute scene mutations with atomic apply, post-verify, and optional save."
     "\n    1. Validate plan_id exists and not expired (TTL 600s)"
     "\n    2. Reject empty input and commands outside the Unity-Undo-safe scene allowlist"
     "\n    3. Execute an atomic, stop-on-error batch"
     "\n    4. On batch failure/rollback: stop without verification or save"
     "\n    5. If verify: require clean references and console before save"
     "\n    6. If save: save only after a successful batch and verification"
     "\n    7. Return applied, verified, and saved states separately"
     "\n    Allowed commands: attach_uitk, auto_wire, autofit_collider, create_node,"
     "\n    create_ui, delete_node, manage_component, rename_node, set_active,"
     "\n    reparent_node, set_component_property, set_property_delta, set_rect, set_sibling_index,"
     "\n    unwire_event, wire_event. Use execute_batch for all other command types."
    )
    from .. import transaction as _biome_body_mod
    return await _biome_body_mod._apply_scene_change_body(
        plan_id=plan_id,
        commands=commands,
        verify=verify,
        save=save,
    )


tools.expect('apply_template', 'RW', "Apply a scene template (.cs file from .claude/templates/).", (
    ('name', str),
    ('params', ostr, None),
))
tools.expect_body('apply_template', 'skills')


@tools.provide
async def apply_template(
    name: str,
    params: ostr = None,
) -> str:
    ("Apply a scene template (.cs file from .claude/templates/)."
     "\n    params: comma-separated key=value pairs for ${key} replacement."
     "\n    Example: apply_template('level_setup', 'player_pos=(0,0,0),count=3')"
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._apply_template_body(
        name=name,
        params=params,
    )


tools.expect('ask', 'RO', "Answer a read-only question about the Unity scene (AI-routed, not interactive — use `ask_user` to show a UI card and wait for user input).", (
    ('question', str),
))
tools.expect_body('ask', 'ask_tool')


@tools.provide
async def ask(
    question: str,
) -> str:
    ("Answer a read-only question about the Unity scene (AI-routed, not interactive — use `ask_user` to show a UI card and wait for user input)."
     "\n    Routes to deterministic tool plans for common patterns,"
     "\n    uses Haiku summarization for complex multi-tool results."
    )
    from .. import ask_tool as _biome_body_mod
    return await _biome_body_mod._ask_body(
        question=question,
    )


tools.expect('ask_user', 'RO', "Show a question card in Unity chat; wait for user answer (interactive UI — use `ask` for read-only AI scene questions instead).", (
    ('questions', str),
))


@tools.provide
async def ask_user(
    questions: str,
) -> str:
    ("Show a question card in Unity chat; wait for user answer (interactive UI — use `ask` for read-only AI scene questions instead)."
     "\n    questions: JSON array matching AskUserQuestion schema:"
     "\n    [{\"question\":\"...\",\"header\":\"...\",\"options\":[{\"label\":\"...\"}],\"multiSelect\":false}]"
     "\n    Returns JSON map of question→answer (or free text if Other field used)."
     "\n    Use this instead of AskUserQuestion for in-Unity interactive prompts."
    )
    return await _send('ask_user', _args(
        questions=rt.w_str(questions),
    ))


tools.expect('asset', 'RW', "Asset database. Creates, moves, or deletes assets. No confirmation required.", (
    ('action', str),
    ('path', ostr, None),
    ('type', ostr, None),
    ('name', ostr, None),
    ('folder', ostr, None),
    ('source', ostr, None),
    ('dest', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('recursive', bool, False),
    ('labels', ostr, None),
    ('output', ostr, None),
    ('include_deps', bool, True),
    ('content', ostr, None),
    ('class_name', ostr, None),
    ('path_only', bool, False),
))
tools.actions('asset', (
    ('find', "type+name+folder+labels"),
    ('get_info', ""),
    ('create', "type=Folder|Material|PhysicMaterial|AnimatorController|ScriptableObject (class= required for SO)"),
    ('move', "moves .meta correctly"),
    ('validate_move', "path_only=True: syntax only, skips the folder-existence check (preflight)"),
    ('duplicate', ""),
    ('delete', ""),
    ('get_dependencies', "forward deps"),
    ('find_dependents', "reverse deps (who references this asset)"),
    ('import_settings', ""),
    ('export_package', "path+output[+include_deps=false to skip deps]"),
    ('import_package', "path (filesystem)"),
    ('read_text', "path"),
    ('write_text', "path+content"),
    ('reimport', "path"),
))
tools.expect_body('asset', 'asset')


@tools.provide
async def asset(
    action: str,
    path: ostr = None,
    type: ostr = None,
    name: ostr = None,
    folder: ostr = None,
    source: ostr = None,
    dest: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    recursive: bool = False,
    labels: ostr = None,
    output: ostr = None,
    include_deps: bool = True,
    content: ostr = None,
    class_name: ostr = None,
    path_only: bool = False,
) -> str:
    ("Asset database. Creates, moves, or deletes assets. No confirmation required."
     "\n    move/validate_move: source+dest (Assets/ paths)."
    )
    from .. import asset as _biome_body_mod
    return await _biome_body_mod._asset_body(
        action=action,
        path=path,
        type=type,
        name=name,
        folder=folder,
        source=source,
        dest=dest,
        prop=prop,
        value=value,
        recursive=recursive,
        labels=labels,
        output=output,
        include_deps=include_deps,
        content=content,
        class_name=class_name,
        path_only=path_only,
    )


tools.expect('attach_uitk', 'RW', "Attach UIDocument (or PanelRenderer on Unity 6.4+) to a GameObject (use for UI Toolkit runtime panels).", (
    ('path', str),
    ('uxml', ostr, None),
    ('panel_settings', ostr, None),
    ('sort_order', oint, None),
))


@tools.provide
async def attach_uitk(
    path: str,
    uxml: ostr = None,
    panel_settings: ostr = None,
    sort_order: oint = None,
) -> str:
    ("Attach UIDocument (or PanelRenderer on Unity 6.4+) to a GameObject (use for UI Toolkit runtime panels)."
     "\n    Side effect: mutates the scene by adding one Undo-recorded UIDocument after validating"
     "\n    every supplied asset; it does not create UXML or PanelSettings assets."
     "\n    path: scene path to the target GameObject."
     "\n    uxml: Assets/ path to .uxml VisualTreeAsset (optional; component added without VTA if omitted)."
     "\n    panel_settings: optional Assets/ path to a PanelSettings asset; omitted leaves the field unset."
     "\n    sort_order: UIDocument.sortingOrder (default 0; ignored on Unity 6.4+ PanelRenderer)."
     "\n    err: if UIDocument or PanelRenderer already present — remove it first or use inspect_uitk/uitk_element."
     "\n    "
    )
    return await _send('attach_uitk', _args(
        path=rt.w_str(path),
        uxml=rt.w_ostr(uxml),
        panel_settings=rt.w_ostr(panel_settings),
        sort_order=rt.w_oint(sort_order, raw=True),
    ))


tools.expect('auto_fix', 'RO', "Analyze recent Unity errors and ask MCP client sampling for a fix suggestion.", (
    ('ctx', Any),
))
tools.expect('auto_wire', 'RW', "Fill null ObjectReference fields on a GameObject by matching field name or type to scene objects. Mutates scene when dry_run=False. No confirmation required.", (
    ('path', str),
    ('dry_run', bool, False),
))


@tools.provide
async def auto_wire(
    path: str,
    dry_run: bool = False,
) -> str:
    ("Fill null ObjectReference fields on a GameObject by matching field name or type to scene objects. Mutates scene when dry_run=False. No confirmation required."
     "\n    dry_run=true previews without applying. Returns wired/ambiguous/no-match summary."
    )
    return await _send('auto_wire', _args(
        path=rt.w_str(path),
        dry_run=rt.w_bool(dry_run, False),
    ))


tools.expect('autofit_collider', 'RW', "Auto-fit collider to mesh/renderer bounds. type: box|sphere|capsule.", (
    ('path', str),
    ('type', str, "box"),
))


@tools.provide
async def autofit_collider(
    path: str,
    type: str = "box",
) -> str:
    ("Auto-fit collider to mesh/renderer bounds. type: box|sphere|capsule."
    )
    return await _send('autofit_collider', _args(
        path=rt.w_str(path),
        type=rt.w_str(type),
    ))


tools.expect('await_compile', 'RO', "Block until Unity finishes compiling + reloading, then return compile errors.", (
    ('timeout', float, 60.0),
    ('expected_generation', oint, None),
))
tools.expect_body('await_compile', 'code_intel')


@tools.provide
async def await_compile(
    timeout: float = 60.0,
    expected_generation: oint = None,
) -> str:
    ("Block until Unity finishes compiling + reloading, then return compile errors."
     "\n    Use after writing .cs files instead of sleep. Returns errors or 'compile clean (Xs)'."
     "\n    Handles domain reload disconnects transparently. timeout=0 → immediate check, no loop."
     "\n    Epoch-aware via sync_status when available (+10 from MAJOR-1); falls back to compile_status."
    )
    from .. import code_intel as _biome_body_mod
    return await _biome_body_mod._await_compile_body(
        timeout=timeout,
        expected_generation=expected_generation,
    )


tools.expect('bake', 'RW', "Bake operations.", (
    ('target', str),
    ('action', ostr, None),
))


@tools.provide
async def bake(
    target: str,
    action: ostr = None,
) -> str:
    ("Bake operations."
     "\n    target: lighting|occlusion."
     "\n    action (lighting): start(default)|status|cancel|clear|settings."
     "\n    action (occlusion): start(default)|status|clear."
     "\n    Poll status after start — lighting bake is async."
    )
    return await _send('bake', _args(
        target=rt.w_str(target),
        action=rt.w_ostr(action),
    ))


tools.expect('execute_batch', 'RW', "Execute multiple commands in one call. Use for 2+ ops — reads AND writes. commands: one per line (cmd key=value). on_error: continue|stop (default continue). timeout: seconds (default 75; inner soft-timeout capped at 60s). atomic: reverts prior Undo-recorded mutations on failure; external/file/asset/package/process effects may remain. PREFER over individual tool calls.", (
    ('commands', str),
    ('on_error', str, "continue"),
    ('timeout', float, 75.0),
    ('atomic', bool, False),
    ('validate_aliases', bool, False),
))
tools.expect_body('execute_batch', 'batch')


@tools.provide
async def execute_batch(
    commands: str,
    on_error: str = "continue",
    timeout: float = 75.0,
    atomic: bool = False,
    validate_aliases: bool = False,
) -> str:
    ("Execute multiple commands in one call. Use for 2+ ops — reads AND writes. commands: one per line (cmd key=value). on_error: continue|stop (default continue). timeout: seconds (default 75; inner soft-timeout capped at 60s). atomic: reverts prior Undo-recorded mutations on failure; external/file/asset/package/process effects may remain. PREFER over individual tool calls."
    )
    from .. import batch as _biome_body_mod
    return await _biome_body_mod._execute_batch_body(
        commands=commands,
        on_error=on_error,
        timeout=timeout,
        atomic=atomic,
        validate_aliases=validate_aliases,
    )


tools.expect('brief_build', 'RO', "Use to get a snapshot of project state before starting work.", (
    ('kinds', str, "console,compile_errors,hierarchy"),
    ('budget', int, 2000),
))
tools.expect_body('brief_build', 'brief_tool')


@tools.provide
async def brief_build(
    kinds: str = "console,compile_errors,hierarchy",
    budget: int = 2000,
) -> str:
    ("Use to get a snapshot of project state before starting work."
     "\n    Returns compact text block with requested context within token budget."
     "\n    kinds: comma-separated subset of: console, compile_errors, hierarchy, selection, profiler"
     "\n    budget: max token estimate (default 2000; 1 token ≈ 4 chars)"
    )
    from .. import brief_tool as _biome_body_mod
    return await _biome_body_mod._brief_build_body(
        kinds=kinds,
        budget=budget,
    )


tools.expect('budget_status', 'RO', "Returns Haiku cost: session/cap/day/skipped features. Text format.", (
))
tools.expect_body('budget_status', 'budget_tool')


@tools.provide
async def budget_status(
) -> str:
    ("Returns Haiku cost: session/cap/day/skipped features. Text format."
    )
    from .. import budget_tool as _biome_body_mod
    return await _biome_body_mod._budget_status_body(
    )


tools.expect('build', 'RW', "Build player.", (
    ('action', str),
    ('target', ostr, None),
    ('scenes', ostr, None),
    ('path', ostr, None),
    ('dev', bool, False),
))
tools.actions('build', (
    ('build', ""),
))


@tools.provide
async def build(
    action: str,
    target: ostr = None,
    scenes: ostr = None,
    path: ostr = None,
    dev: bool = False,
) -> str:
    ("Build player."
     "\n    target: StandaloneWindows64|StandaloneOSX|Android|iOS|WebGL (default: active)."
     "\n    scenes: comma-sep asset paths (default: Build Settings list)."
     "\n    path: output path (default: Builds/<target>)."
     "\n    dev: development build flag."
    )
    return await _send('build', _args(
        action=rt.w_str(action),
        target=rt.w_ostr(target),
        scenes=rt.w_ostr(scenes),
        path=rt.w_ostr(path),
        dev=rt.w_bool(dev, False),
    ))


tools.expect('cancel_test_run', 'RW_IDEM', "Request cancellation of one exact test run; cancellation is asynchronous.", (
    ('run_id', str),
))


@tools.provide
async def cancel_test_run(
    run_id: str,
) -> str:
    ("Request cancellation of one exact test run; cancellation is asynchronous."
    )
    return await _send('cancel_test_run', _args(
        run_id=rt.w_str(run_id),
    ))


tools.expect('check_colliders', 'RO', "Check collider issues: triggers without Rigidbody, negative scale, micro colliders. Scans whole scene if no path given.", (
    ('path', ostr, None),
))


@tools.provide
async def check_colliders(
    path: ostr = None,
) -> str:
    ("Check collider issues: triggers without Rigidbody, negative scale, micro colliders. Scans whole scene if no path given."
    )
    return await _send('check_colliders', _args(
        path=rt.w_ostr(path),
    ))


tools.expect('checkpoint', 'RW', "Create a named Undo checkpoint. Use before major scene changes. Allows rollback via Ctrl+Z in Unity.", (
    ('label', str, "checkpoint"),
))


@tools.provide
async def checkpoint(
    label: str = "checkpoint",
) -> str:
    ("Create a named Undo checkpoint. Use before major scene changes. Allows rollback via Ctrl+Z in Unity."
    )
    return await _send('checkpoint', _args(
        label=rt.w_str(label),
    ))


tools.expect('checkpoint_create', 'RW', "Create a durable checkpoint before an agent turn.", (
    ('paths', str, ""),
))
tools.expect_body('checkpoint_create', 'checkpoint_tool')


@tools.provide
async def checkpoint_create(
    paths: str = "",
) -> str:
    ("Create a durable checkpoint before an agent turn."
     "\n    paths: comma-separated file paths to snapshot. Empty = open dirty scenes."
    )
    from .. import checkpoint_tool as _biome_body_mod
    return await _biome_body_mod._checkpoint_create_body(
        paths=paths,
    )


tools.expect('checkpoint_restore', 'DEL', "Restore files to their pre-turn state.", (
    ('checkpoint_id', str),
    ('force', bool, False),
))
tools.expect_body('checkpoint_restore', 'checkpoint_tool')


@tools.provide
async def checkpoint_restore(
    checkpoint_id: str,
    force: bool = False,
) -> str:
    ("Restore files to their pre-turn state."
     "\n    Tries Unity Undo first when domain stamp matches; falls back to file restore."
     "\n    MVP: after_refs always empty — no ChangeSet-based conflict detection yet."
    )
    from .. import checkpoint_tool as _biome_body_mod
    return await _biome_body_mod._checkpoint_restore_body(
        checkpoint_id=checkpoint_id,
        force=force,
    )


tools.expect('compile_preflight', 'RO', "Validate C# WITHOUT writing/recompiling (Roslyn). Use before writing .cs — catches typos in ~200ms vs 30s recompile.", (
    ('file_path', str),
    ('new_content', str),
))
tools.expect_body('compile_preflight', 'code_intel')


@tools.provide
async def compile_preflight(
    file_path: str,
    new_content: str,
) -> str:
    ("Validate C# WITHOUT writing/recompiling (Roslyn). Use before writing .cs — catches typos in ~200ms vs 30s recompile."
     "\n    file_path: Assets-relative. new_content: full file. Returns OK preflight (ms) / ERR preflight + diagnostics / [ROSLYN UNAVAILABLE]."
    )
    from .. import code_intel as _biome_body_mod
    return await _biome_body_mod._compile_preflight_body(
        file_path=file_path,
        new_content=new_content,
    )


tools.expect('configure_objects', 'RW', "Configure multiple objects at once.", (
    ('config', str),
))
tools.expect_body('configure_objects', 'autobatch')


@tools.provide
async def configure_objects(
    config: str,
) -> str:
    ("Configure multiple objects at once."
     "\n    Format: /Path component.prop=value [...] per line."
     "\n    Example:"
     "\n    /NPC1 Transform.m_LocalPosition=(1,0,0) Health.maxHp=100"
     "\n    /NPC2 Transform.m_LocalPosition=(3,0,0)"
    )
    from .. import autobatch as _biome_body_mod
    return await _biome_body_mod._configure_objects_body(
        config=config,
    )


tools.expect('mark_console', 'RO', "Create a console watermark. Returns mark_id encoding current timestamp.", (
    ('label', str, ""),
))
tools.expect_body('mark_console', 'console')


@tools.provide
async def mark_console(
    label: str = "",
) -> str:
    ("Create a console watermark. Returns mark_id encoding current timestamp."
     "\n    Pass to get_console_logs_since() to retrieve only logs after this point."
     "\n    Pure Python — no TCP call."
    )
    from .. import console as _biome_body_mod
    return await _biome_body_mod._mark_console_body(
        label=label,
    )


tools.expect('create_node', 'RW', "Create new GameObject. components: comma-separated types to add on creation. primitive: Cube|Sphere|Cylinder|Capsule|Plane|Quad. prefab_path: instantiate from prefab asset. scene: create in named loaded scene (omit = active scene).", (
    ('name', str),
    ('parent', ostr, None),
    ('components', ostr, None),
    ('primitive', ostr, None),
    ('prefab_path', ostr, None),
    ('scene', ostr, None),
))


@tools.provide
async def create_node(
    name: str,
    parent: ostr = None,
    components: ostr = None,
    primitive: ostr = None,
    prefab_path: ostr = None,
    scene: ostr = None,
) -> str:
    ("Create new GameObject. components: comma-separated types to add on creation. primitive: Cube|Sphere|Cylinder|Capsule|Plane|Quad. prefab_path: instantiate from prefab asset. scene: create in named loaded scene (omit = active scene)."
    )
    return await _send('create_node', _args(
        name=rt.w_str(name),
        parent=rt.w_ostr(parent),
        components=rt.w_ostr(components),
        primitive=rt.w_ostr(primitive),
        prefab_path=rt.w_ostr(prefab_path),
        scene=rt.w_ostr(scene),
    ))


tools.expect('create_ui', 'RW', "Create UI element with smart defaults. type: Canvas|Panel|Button|Text|Image|Toggle|Slider|InputField|ScrollView. Auto-creates Canvas if needed. render_mode: SSO (ScreenSpaceOverlay, default)|SSC (ScreenSpaceCamera)|WorldSpace. font_min/font_max: enable TMP autoSizing for Text type.", (
    ('type', str),
    ('name', ostr, None),
    ('parent', ostr, None),
    ('anchor', ostr, None),
    ('pos', ostr, None),
    ('size', ostr, None),
    ('pivot', ostr, None),
    ('color', ostr, None),
    ('text', ostr, None),
    ('font_size', ostr, None),
    ('render_mode', ostr, None),
    ('font_min', ostr, None),
    ('font_max', ostr, None),
))


@tools.provide
async def create_ui(
    type: str,
    name: ostr = None,
    parent: ostr = None,
    anchor: ostr = None,
    pos: ostr = None,
    size: ostr = None,
    pivot: ostr = None,
    color: ostr = None,
    text: ostr = None,
    font_size: ostr = None,
    render_mode: ostr = None,
    font_min: ostr = None,
    font_max: ostr = None,
) -> str:
    ("Create UI element with smart defaults. type: Canvas|Panel|Button|Text|Image|Toggle|Slider|InputField|ScrollView. Auto-creates Canvas if needed. render_mode: SSO (ScreenSpaceOverlay, default)|SSC (ScreenSpaceCamera)|WorldSpace. font_min/font_max: enable TMP autoSizing for Text type."
    )
    return await _send('create_ui', _args(
        type=rt.w_str(type),
        name=rt.w_ostr(name),
        parent=rt.w_ostr(parent),
        anchor=rt.w_ostr(anchor),
        pos=rt.w_ostr(pos),
        size=rt.w_ostr(size),
        pivot=rt.w_ostr(pivot),
        color=rt.w_ostr(color),
        text=rt.w_ostr(text),
        font_size=rt.w_ostr(font_size),
        render_mode=rt.w_ostr(render_mode),
        font_min=rt.w_ostr(font_min),
        font_max=rt.w_ostr(font_max),
    ))


tools.expect('debug', 'RO', "AI-assisted scene debug: gather diagnostic context based on symptom (not compile/reload — use `diagnose` for that; not runtime state — use `debug_animator` or `debug_physics`).", (
    ('symptom', str, ""),
    ('path', str, ""),
    ('gather', str, ""),
))
tools.expect_body('debug', 'debug_tool')


@tools.provide
async def debug(
    symptom: str = "",
    path: str = "",
    gather: str = "",
) -> str:
    ("AI-assisted scene debug: gather diagnostic context based on symptom (not compile/reload — use `diagnose` for that; not runtime state — use `debug_animator` or `debug_physics`)."
     "\n    symptom: Natural language description (\"enemy doesn't move\", \"button not clickable\")"
     "\n    path: Optional target object path (\"/Enemy_01\")"
     "\n    gather: Override comma-separated batch-safe tool names (\"inspect,get_console_logs\")"
     "\n    Returns structured diagnostic text for LLM analysis."
    )
    from .. import debug_tool as _biome_body_mod
    return await _biome_body_mod._debug_body(
        symptom=symptom,
        path=path,
        gather=gather,
    )


tools.expect('debug_animator', 'RO', "[Play Mode] Read Animator state: layers, transitions, parameters (use `debug` for scene; `diagnose` for compile).", (
    ('path', str),
))


@tools.provide
async def debug_animator(
    path: str,
) -> str:
    ("[Play Mode] Read Animator state: layers, transitions, parameters (use `debug` for scene; `diagnose` for compile)."
     "\n    path: scene path to GameObject with Animator component."
    )
    return await _send('debug_animator', _args(
        path=rt.w_str(path),
    ))


tools.expect('debug_physics', 'RO', "[Play Mode] Read Rigidbody state, colliders, contacts, and nearby objects (use `debug` for scene; `diagnose` for compile).", (
    ('path', str),
    ('radius', float, 5.0),
))


@tools.provide
async def debug_physics(
    path: str,
    radius: float = 5.0,
) -> str:
    ("[Play Mode] Read Rigidbody state, colliders, contacts, and nearby objects (use `debug` for scene; `diagnose` for compile)."
     "\n    path: scene path to GameObject."
     "\n    radius: overlap sphere radius for nearby detection (default 5m)."
    )
    return await _send('debug_physics', _args(
        path=rt.w_str(path),
        radius=rt.w_float(radius, raw=True),
    ))


tools.expect('delete_node', 'DEL', "Delete GameObject by instance ID or scene path. Deletes scene objects. No confirmation required. Provide one. force=True to delete non-empty containers.", (
    ('id', oint, None),
    ('path', ostr, None),
    ('force', bool, False),
))


@tools.provide
async def delete_node(
    id: oint = None,
    path: ostr = None,
    force: bool = False,
) -> str:
    ("Delete GameObject by instance ID or scene path. Deletes scene objects. No confirmation required. Provide one. force=True to delete non-empty containers."
    )
    return await _send('delete_node', _args(
        id=rt.w_oint(id),
        path=rt.w_ostr(path),
        force=rt.w_bool(force, False),
    ))


tools.expect('diagnose', 'RO', "Read Unity compile/reload fact-signals atomically; returns typed verdict. For scene symptom analysis, use `debug`. For runtime component state, use `debug_animator` or `debug_physics`.", (
    ('prev_mvid', str, ""),
    ('expected_compile', bool, True),
))
tools.expect_body('diagnose', 'diagnose')


@tools.provide
async def diagnose(
    prev_mvid: str = "",
    expected_compile: bool = True,
) -> str:
    ("Read Unity compile/reload fact-signals atomically; returns typed verdict. For scene symptom analysis, use `debug`. For runtime component state, use `debug_animator` or `debug_physics`."
     "\n    prev_mvid: MVID from before a sync operation. When provided, enables STALE-DOMAIN"
     "\n    detection (unchanged MVID after intended recompile). Pass '' for standalone probing."
     "\n    expected_compile: True when a compile was explicitly triggered (default)."
     "\n    False for Bee cache-hit / will_compile=false / reverted-edit probes — prevents"
     "\n    false STALE-DOMAIN on legitimately-frozen MVID (A5/G27)."
     "\n    Returns: CLEAN-LIVE / FAIL:<CS> / STALE-DOMAIN / WEDGE-ENGINE / WEDGE-STATE /"
     "\n             BUILD-FAILED-WEDGE / STALE-CACHE / TESTS-INVISIBLE / REBUILDING /"
     "\n             NO-OP / UNKNOWN"
    )
    from .. import diagnose as _biome_body_mod
    return await _biome_body_mod._diagnose_body(
        prev_mvid=prev_mvid,
        expected_compile=expected_compile,
    )


tools.expect('discover_tools', 'RO', "Find and enable tools by category.", (
    ('category', ostr, None),
    ('enable', bool, True),
    ('include_legacy', bool, False),
    ('structured', bool, False),
    ('ctx', Any, None),
)
, session=True)
tools.expect('do', 'RW', "Convert natural language intent into Unity scene operations. Use when scene structure unknown or task is ambiguous. NOT for targeted mutations on known objects — use execute_batch directly.", (
    ('intent', str),
    ('dry_run', bool, False),
))
tools.expect_body('do', 'do_tool')


@tools.provide
async def do(
    intent: str,
    dry_run: bool = False,
) -> str:
    ("Convert natural language intent into Unity scene operations. Use when scene structure unknown or task is ambiguous. NOT for targeted mutations on known objects — use execute_batch directly."
     "\n    Haiku generates a batch DSL plan, which is validated then executed."
     "\n    dry_run=True returns the plan without executing it."
    )
    from .. import do_tool as _biome_body_mod
    return await _biome_body_mod._do_body(
        intent=intent,
        dry_run=dry_run,
    )


tools.expect('doctor', 'RW', "Run health diagnostics. fix=True removes safe stale port/lock files.", (
    ('fix', bool, False),
))
tools.expect_body('doctor', 'meta')


@tools.provide
async def doctor(
    fix: bool = False,
) -> str:
    ("Run health diagnostics. fix=True removes safe stale port/lock files."
    )
    from .. import meta as _biome_body_mod
    return await _biome_body_mod._doctor_body(
        fix=fix,
    )


tools.expect('editor', 'RW', "Editor state/control.", (
    ('action', str, "state"),
    ('path', ostr, None),
    ('paths', ostr, None),
    ('enable', obool, None),
))
tools.actions('editor', (
    ('state', ""),
    ('mutation_mode', "omit enable to query current intent; enable=True/False to set it"),
    ('play', ""),
    ('pause', ""),
    ('stop', ""),
    ('select', "path (single) or paths (comma-sep multi, e.g. \"/Player,/Enemy,/NPC\")"),
    ('project_path', ""),
))
tools.expect_body('editor', 'editor_control')


@tools.provide
async def editor(
    action: str = "state",
    path: ostr = None,
    paths: ostr = None,
    enable: obool = None,
) -> str:
    ("Editor state/control."
    )
    from .. import editor_control as _biome_body_mod
    return await _biome_body_mod._editor_body(
        action=action,
        path=path,
        paths=paths,
        enable=enable,
    )


tools.expect('execute_code', 'RW', "Execute C# code in Unity Editor via Roslyn. 10-40x faster than recompile.", (
    ('code', str),
    ('undo_label', str, "execute_code"),
))


@tools.provide
async def execute_code(
    code: str,
    undo_label: str = "execute_code",
) -> str:
    ("Execute C# code in Unity Editor via Roslyn. 10-40x faster than recompile."
     "\n    Security uses a configurable source-pattern scan; the default AllowAll level skips it. Execution is not sandboxed."
     "\n    Bare statements are auto-wrapped in a static class — no boilerplate needed."
     "\n    Example: \"var go = new GameObject(\\\"Test\\\"); return go.name;\""
    )
    return await _send('execute_code', _args(
        code=rt.w_str(code),
        undo_label=rt.w_str(undo_label),
    ))


tools.expect('export_playtest_aliases_to_defs', 'RW', "Export PlaytestConfig.asset aliases to a readable .defs text file.", (
    ('asset', str, "Assets/Configs/PlaytestConfig.asset"),
    ('defs', str, "Assets/PlaytestDefs/farm_core.defs"),
))


@tools.provide
async def export_playtest_aliases_to_defs(
    asset: str = "Assets/Configs/PlaytestConfig.asset",
    defs: str = "Assets/PlaytestDefs/farm_core.defs",
) -> str:
    ("Export PlaytestConfig.asset aliases to a readable .defs text file."
     "\n    asset: asset path to PlaytestConfig (default: Assets/Configs/PlaytestConfig.asset)."
     "\n    defs: project-relative output path (default: Assets/PlaytestDefs/farm_core.defs)."
    )
    return await _send('export_playtest_aliases_to_defs', _args(
        asset=rt.w_str(asset),
        defs=rt.w_str(defs),
    ))


tools.expect('find_nodes', 'RO', "Find objects by criteria. Use search_scene for complex queries. Does NOT support: parent, path, active/inactive filtering, regex. Only: name (substring), tag, layer, component (full namespace).", (
    ('name', ostr, None),
    ('tag', ostr, None),
    ('layer', ostr, None),
    ('component', ostr, None),
))


@tools.provide
async def find_nodes(
    name: ostr = None,
    tag: ostr = None,
    layer: ostr = None,
    component: ostr = None,
) -> str:
    ("Find objects by criteria. Use search_scene for complex queries. Does NOT support: parent, path, active/inactive filtering, regex. Only: name (substring), tag, layer, component (full namespace)."
    )
    return await _send('find_nodes', _args(
        name=rt.w_ostr(name),
        tag=rt.w_ostr(tag),
        layer=rt.w_ostr(layer),
        component=rt.w_ostr(component),
    ))


tools.expect('fingerprint', 'RO', "Scene state hash. Returns fp:XXXXXXXX. If unchanged, skip re-reading. ~5 tokens.", (
    ('path', ostr, None),
    ('depth', int, 3),
))


@tools.provide
async def fingerprint(
    path: ostr = None,
    depth: int = 3,
) -> str:
    ("Scene state hash. Returns fp:XXXXXXXX. If unchanged, skip re-reading. ~5 tokens."
    )
    return await _send('fingerprint', _args(
        path=rt.w_ostr(path),
        depth=rt.w_int(depth, raw=True),
    ))


tools.expect('get_capabilities', 'RO', "Unity version, platform, render pipeline, scripting backend, and optional packages available.", (
))


@tools.provide
async def get_capabilities(
) -> str:
    ("Unity version, platform, render pipeline, scripting backend, and optional packages available."
    )
    return await _send('get_capabilities', _args(
    ))


tools.expect('get_changes', 'RW', "Get Unity editor changes since last call. Tracks: hierarchy changes, undo/redo,", (
    ('clear', bool, True),
))


@tools.provide
async def get_changes(
    clear: bool = True,
) -> str:
    ("Get Unity editor changes since last call. Tracks: hierarchy changes, undo/redo,"
     "\n    play mode, scene open/save, selection. Returns chronological event list or NO_CHANGES."
    )
    return await _send('get_changes', _args(
        clear=rt.w_bool(clear),
    ))


tools.expect('get_changeset', 'RO', "Return the current ChangeSet: accumulated mutations this session.", (
))
tools.expect_body('get_changeset', 'changeset_tool')


@tools.provide
async def get_changeset(
) -> str:
    ("Return the current ChangeSet: accumulated mutations this session."
     "\n    Use after any mutation sequence to review what changed."
    )
    from .. import changeset_tool as _biome_body_mod
    return await _biome_body_mod._get_changeset_body(
    )


tools.expect('get_compile_errors', 'RO', "Compilation errors with file:line:column. Not lost on Console.Clear(). Structured, typed.", (
))
tools.expect_body('get_compile_errors', 'console')


@tools.provide
async def get_compile_errors(
) -> str:
    ("Compilation errors with file:line:column. Not lost on Console.Clear(). Structured, typed."
    )
    from .. import console as _biome_body_mod
    return await _biome_body_mod._get_compile_errors_body(
    )


tools.expect('get_component', 'RO', "Component properties as key-value. For MULTIPLE objects, use inspect(paths='a,b,c') instead — 1 call vs N.", (
    ('path', str),
    ('type', str, ""),
    ('fields', ostr, None),
    ('full', bool, False),
    ('compress', bool, False),
    ('component', ostr, None),
))
tools.expect_body('get_component', 'objects')


@tools.provide
async def get_component(
    path: str,
    type: str = "",
    fields: ostr = None,
    full: bool = False,
    compress: bool = False,
    component: ostr = None,
) -> str:
    ("Component properties as key-value. For MULTIPLE objects, use inspect(paths='a,b,c') instead — 1 call vs N."
     "\n    fields: comma-separated field names to keep (e.g. 'mass,position') — projects the result to save tokens; shows requested fields even at default values. Aliases: position, rotation, scale, mass, enabled, active, name."
     "\n    full=True: bypass distillation, return raw response. compress=True: strip default values before transfer."
     "\n    component: alias for type= (backward-compat with set_component_property naming). type= wins when both provided."
    )
    from .. import objects as _biome_body_mod
    return await _biome_body_mod._get_component_body(
        path=path,
        type=type,
        fields=fields,
        full=full,
        compress=compress,
        component=component,
    )


tools.expect('list_components', 'RO', "List all components on object by instance ID.", (
    ('id', int),
))


@tools.provide
async def list_components(
    id: int,
) -> str:
    ("List all components on object by instance ID."
    )
    return await _send('list_components', _args(
        id=rt.w_int(id, raw=True),
    ))


tools.expect('get_console_logs', 'RO', "Recent console logs. For C# compile errors use get_compile_errors instead. keyword: case-insensitive substring filter. count_only: return N matches as string. since: only logs from last N seconds.", (
    ('count', int, 10),
    ('level', ostr, None),
    ('first', int, 0),
    ('keyword', ostr, None),
    ('count_only', bool, False),
    ('since', ofloat, None),
))


@tools.provide
async def get_console_logs(
    count: int = 10,
    level: ostr = None,
    first: int = 0,
    keyword: ostr = None,
    count_only: bool = False,
    since: ofloat = None,
) -> str:
    ("Recent console logs. For C# compile errors use get_compile_errors instead. keyword: case-insensitive substring filter. count_only: return N matches as string. since: only logs from last N seconds."
    )
    return await _send('get_console_logs', _args(
        count=rt.w_int(count, raw=True),
        level=rt.w_ostr(level),
        first=rt.w_int(first, 0, raw=True),
        keyword=rt.w_ostr(keyword),
        count_only=rt.w_bool(count_only, False),
        since=rt.w_ofloat(since, raw=True),
    ))


tools.expect('get_console_logs_since', 'RO', "Console entries after the watermark created by mark_console().", (
    ('mark_id', str),
    ('level', ostr, None),
    ('count', int, 500),
    ('keyword', ostr, None),
    ('count_only', bool, False),
))
tools.expect_body('get_console_logs_since', 'console')


@tools.provide
async def get_console_logs_since(
    mark_id: str,
    level: ostr = None,
    count: int = 500,
    keyword: ostr = None,
    count_only: bool = False,
) -> str:
    ("Console entries after the watermark created by mark_console()."
     "\n    mark_id: string from mark_console() or bare float timestamp."
     "\n    level: optional filter ('error,exception,assert')."
     "\n    keyword: case-insensitive substring filter."
     "\n    count_only: return match count as string."
     "\n    count: max entries to return (default 500)."
    )
    from .. import console as _biome_body_mod
    return await _biome_body_mod._get_console_logs_since_body(
        mark_id=mark_id,
        level=level,
        count=count,
        keyword=keyword,
        count_only=count_only,
    )


tools.expect('get_enabled_tools', 'RO', "List enabled tool names, comma-separated.", (
))


@tools.provide
async def get_enabled_tools(
) -> str:
    ("List enabled tool names, comma-separated."
    )
    return await _send('get_enabled_tools', _args(
    ))


tools.expect('get_frame_stats', 'RO', "Current frame performance snapshot (fps, cpu, gpu, memory, draw calls). No session needed.", (
    ('include', str, ""),
))


@tools.provide
async def get_frame_stats(
    include: str = "",
) -> str:
    ("Current frame performance snapshot (fps, cpu, gpu, memory, draw calls). No session needed."
     "\n    include: narrow output — e.g. 'gc' for GC stats only."
    )
    return await _send('get_frame_stats', _args(
        include=rt.w_str(include, ""),
    ))


tools.expect('get_scene_tree', 'RO', "Scene hierarchy as text tree. For finding specific object by name/type use search_scene. Max 3000 nodes. Use filter/depth to narrow. Set components=true to see component types. Set compress=true to group repeated slots/points/meshes. Set summary=true for compact root-only counts (60-100 tokens). Set incremental=true to get NO_CHANGE if scene unchanged since last call. full=True: bypass distillation. scene: filter to a single scene by name (multi-scene only).", (
    ('depth', int, 2),
    ('root', ostr, None),
    ('filter', ostr, None),
    ('components', bool, False),
    ('compress', bool, False),
    ('summary', bool, False),
    ('incremental', bool, False),
    ('full', bool, False),
    ('scene', ostr, None),
))
tools.expect_body('get_scene_tree', 'scene')


@tools.provide
async def get_scene_tree(
    depth: int = 2,
    root: ostr = None,
    filter: ostr = None,
    components: bool = False,
    compress: bool = False,
    summary: bool = False,
    incremental: bool = False,
    full: bool = False,
    scene: ostr = None,
) -> str:
    ("Scene hierarchy as text tree. For finding specific object by name/type use search_scene. Max 3000 nodes. Use filter/depth to narrow. Set components=true to see component types. Set compress=true to group repeated slots/points/meshes. Set summary=true for compact root-only counts (60-100 tokens). Set incremental=true to get NO_CHANGE if scene unchanged since last call. full=True: bypass distillation. scene: filter to a single scene by name (multi-scene only)."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._get_scene_tree_body(
        depth=depth,
        root=root,
        filter=filter,
        components=components,
        compress=compress,
        summary=summary,
        incremental=incremental,
        full=full,
        scene=scene,
    )


tools.expect('get_memory', 'RO', "Memory snapshot.", (
    ('include', str, "all"),
))


@tools.provide
async def get_memory(
    include: str = "all",
) -> str:
    ("Memory snapshot."
     "\n    include: all|textures|meshes|audio|gc — narrow the asset-type breakdown."
    )
    return await _send('get_memory', _args(
        include=rt.w_str(include, "all"),
    ))


tools.expect('get_metrics', 'RW', "Returns telemetry snapshot. Clears counters when reset=True. No confirmation required. format: text|json.", (
    ('format', str, "text"),
    ('reset', bool, False),
))
tools.expect_body('get_metrics', 'metrics_tool')


@tools.provide
async def get_metrics(
    format: str = "text",
    reset: bool = False,
) -> str:
    ("Returns telemetry snapshot. Clears counters when reset=True. No confirmation required. format: text|json."
    )
    from .. import metrics_tool as _biome_body_mod
    return await _biome_body_mod._get_metrics_body(
        format=format,
        reset=reset,
    )


tools.expect('describe_node', 'RO', "Get ALL components with ALL values. Heavy. Use get_component for single component. full=True: bypass distillation.", (
    ('id', int),
    ('full', bool, False),
))
tools.expect_body('describe_node', 'objects')


@tools.provide
async def describe_node(
    id: int,
    full: bool = False,
) -> str:
    ("Get ALL components with ALL values. Heavy. Use get_component for single component. full=True: bypass distillation."
    )
    from .. import objects as _biome_body_mod
    return await _biome_body_mod._describe_node_body(
        id=id,
        full=full,
    )


tools.expect('get_schema', 'RO', "Get all serialized fields of a component type with types. Use before set_component_property to know exact field names.", (
    ('type', str),
))


@tools.provide
async def get_schema(
    type: str,
) -> str:
    ("Get all serialized fields of a component type with types. Use before set_component_property to know exact field names."
    )
    return await _send('get_schema', _args(
        type=rt.w_str(type),
    ))


tools.expect('get_selection', 'RO', "Currently selected GameObject: path and component list.", (
))


@tools.provide
async def get_selection(
) -> str:
    ("Currently selected GameObject: path and component list."
    )
    return await _send('get_selection', _args(
    ))


tools.expect('get_spatial_context', 'RO', "Collider info + approach vectors + nearby objects within radius. Raycast in Play Mode only.", (
    ('path', str),
    ('radius', float, 5.0),
))


@tools.provide
async def get_spatial_context(
    path: str,
    radius: float = 5.0,
) -> str:
    ("Collider info + approach vectors + nearby objects within radius. Raycast in Play Mode only."
    )
    return await _send('get_spatial_context', _args(
        path=rt.w_str(path),
        radius=rt.w_float(radius),
    ))


tools.expect('get_test_count', 'RO', "Number of edit-mode and play-mode tests in the project.", (
))


@tools.provide
async def get_test_count(
) -> str:
    ("Number of edit-mode and play-mode tests in the project."
    )
    return await _send('get_test_count', _args(
    ))


tools.expect('get_test_progress', 'RO', "Legacy progress facade. Pass run_id to correlate the response.", (
    ('run_id', ostr, None),
))
tools.expect_body('get_test_progress', 'testing')


@tools.provide
async def get_test_progress(
    run_id: ostr = None,
) -> str:
    ("Legacy progress facade. Pass run_id to correlate the response."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._get_test_progress_body(
        run_id=run_id,
    )


tools.expect('get_test_results', 'RO', "Legacy result facade. Pass run_id to prevent reading a stale latest run.", (
    ('run_id', ostr, None),
))
tools.expect_body('get_test_results', 'testing')


@tools.provide
async def get_test_results(
    run_id: ostr = None,
) -> str:
    ("Legacy result facade. Pass run_id to prevent reading a stale latest run."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._get_test_results_body(
        run_id=run_id,
    )


tools.expect('get_test_run', 'RO', "Return the durable JSON snapshot for one exact test run.", (
    ('run_id', str),
    ('compact', bool, False),
))
tools.expect_body('get_test_run', 'testing')


@tools.provide
async def get_test_run(
    run_id: str,
    compact: bool = False,
) -> str:
    ("Return the durable JSON snapshot for one exact test run."
     "\n    Fails closed on terminal-invalid evidence: a snapshot claiming"
     "\n    ``state == \"terminal\"`` that doesn't pass ARC-1/ARC-3 validation (an"
     "\n    honest zero-match filter, a stalled/unresponsive terminal claim, a"
     "\n    corrupted count) comes back as"
     "\n    ``PROTOCOL-ERROR|run_id=...|reason=...|snapshot=...`` instead of the raw"
     "\n    snapshot -- closes the direct-poll path around ``run_tests_wait``'s own"
     "\n    validation."
     "\n    compact=True trims leaf-detail arrays on a non-terminal snapshot (A27) --"
     "\n    use for a tight-cadence poll loop; a terminal snapshot is unaffected."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._get_test_run_body(
        run_id=run_id,
        compact=compact,
    )


tools.expect('get_unity_events', 'RO', "List all UnityEvent persistent listeners in the active scene.", (
    ('path', ostr, None),
))


@tools.provide
async def get_unity_events(
    path: ostr = None,
) -> str:
    ("List all UnityEvent persistent listeners in the active scene."
     "\n    path: optional scene-path prefix filter (e.g. '/UI' to scan only the UI subtree)."
    )
    return await _send('get_unity_events', _args(
        path=rt.w_ostr(path),
    ))


tools.expect('get_watches', 'RO', "Get all active watches and recent log entries.", (
))
tools.expect('inspect', 'RO', "Get components for multiple objects at once. paths: comma-separated. components: comma-separated types (default: all).", (
    ('paths', ostr, None),
    ('components', ostr, None),
    ('fields', ostr, None),
    ('full', bool, False),
    ('compress', bool, False),
    ('find_type', ostr, None),
))
tools.expect_body('inspect', 'objects')


@tools.provide
async def inspect(
    paths: ostr = None,
    components: ostr = None,
    fields: ostr = None,
    full: bool = False,
    compress: bool = False,
    find_type: ostr = None,
) -> str:
    ("Get components for multiple objects at once. paths: comma-separated. components: comma-separated types (default: all)."
     "\n    find_type: component type to find — populates paths automatically (replaces explicit paths)."
     "\n    fields: comma-separated field names to keep across all objects — projects the result to save tokens. full=True: bypass distillation. compress=True: strip default values before transfer."
    )
    from .. import objects as _biome_body_mod
    return await _biome_body_mod._inspect_body(
        paths=paths,
        components=components,
        fields=fields,
        full=full,
        compress=compress,
        find_type=find_type,
    )


tools.expect('inspect_uitk', 'RO', "Inspect the VisualElement tree of a UIDocument or PanelRenderer panel", (
    ('path', ostr, None),
    ('depth', oint, None),
    ('selector', ostr, None),
    ('filter', ostr, None),
    ('show_unity_private', obool, None),
    ('show_style', obool, None),
))
tools.expect_body('inspect_uitk', 'uitk')


@tools.provide
async def inspect_uitk(
    path: ostr = None,
    depth: oint = None,
    selector: ostr = None,
    filter: ostr = None,
    show_unity_private: obool = None,
    show_style: obool = None,
) -> str:
    ("Inspect the VisualElement tree of a UIDocument or PanelRenderer panel"
     "\n    (UI Toolkit only — use `get_component` for UIDocument component fields,"
     "\n    use `get_scene_tree` for the scene GameObject tree,"
     "\n    use `create_ui` for uGUI Canvas elements)."
     "\n    Returns compact text tree with ~N refids; pass ~N to uitk_element as selector."
     "\n    path: scene path to UIDocument or PanelRenderer GameObject (e.g. /HUD), or 'scene' to list all."
     "\n    depth: max traversal depth (default 4; use selector to focus a subtree)."
     "\n    selector: start tree from first matching element (name, .class, TypeName, ~refid)."
     "\n    filter: show only elements whose name or classes contain this substring."
     "\n    show_unity_private: show #unity-* prefixed elements normally hidden by default."
     "\n    show_style: include non-default computed style values per element."
    )
    from .. import uitk as _biome_body_mod
    return await _biome_body_mod._inspect_uitk_body(
        path=path,
        depth=depth,
        selector=selector,
        filter=filter,
        show_unity_private=show_unity_private,
        show_style=show_style,
    )


tools.expect('invoke_method', 'RW', "[Play Mode] Call public method on a component via reflection.", (
    ('path', str),
    ('component', str),
    ('method', str),
    ('args', str, ""),
))


@tools.provide
async def invoke_method(
    path: str,
    component: str,
    method: str,
    args: str = "",
) -> str:
    ("[Play Mode] Call public method on a component via reflection."
     "\n    args: comma-separated values matching method parameters."
     "\n    Example: invoke_method('/Player', 'PlayerController', 'MoveTo', '10,0,5')"
    )
    return await _send('invoke_method', _args(
        path=rt.w_str(path),
        component=rt.w_str(component),
        method=rt.w_str(method),
        args=rt.w_str(args, ""),
    ))


tools.expect('lint_playtest', 'RO', "Static validation for playtest DSL. Read-only — no scene changes. Returns warnings list.", (
    ('path', ostr, None),
    ('script', ostr, None),
))
tools.expect_body('lint_playtest', 'runtime')


@tools.provide
async def lint_playtest(
    path: ostr = None,
    script: ostr = None,
) -> str:
    ("Static validation for playtest DSL. Read-only — no scene changes. Returns warnings list."
     "\n    Checks: $alias resolution, deprecated ALIAS, unimplemented steps, missing ASSERT_CONSOLE_CLEAN."
     "\n    path: project-relative path to .playtest file."
     "\n    script: inline DSL (mutually exclusive with path)."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._lint_playtest_body(
        path=path,
        script=script,
    )


tools.expect('lint_playtest_suite', 'RO', "Read-only preflight check across multiple .playtest files.", (
    ('pattern', ostr, None),
    ('suite_path', ostr, None),
))
tools.expect_body('lint_playtest_suite', 'runtime')


@tools.provide
async def lint_playtest_suite(
    pattern: ostr = None,
    suite_path: ostr = None,
) -> str:
    ("Read-only preflight check across multiple .playtest files."
     "\n    pattern: glob pattern (e.g. 'Playtests/*.playtest') or comma-separated list."
     "\n    suite_path: absolute path to a .suite file (lines = project-relative .playtest paths, # = comment)."
     "\n    Returns: aggregated lint report, one block per file."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._lint_playtest_suite_body(
        pattern=pattern,
        suite_path=suite_path,
    )


tools.expect('lint_scene_refs', 'RO', "Read-only linter for scene references in DSL scripts or batch commands.", (
    ('path', ostr, None),
    ('snippet', ostr, None),
))
tools.expect_body('lint_scene_refs', 'runtime')


@tools.provide
async def lint_scene_refs(
    path: ostr = None,
    snippet: ostr = None,
) -> str:
    ("Read-only linter for scene references in DSL scripts or batch commands."
     "\n    path: project-relative path to .playtest file."
     "\n    snippet: inline DSL or batch commands to lint (mutually exclusive with path)."
     "\n    Checks: unresolved aliases, embedded aliases, missing objects, ambiguous names."
     "\n    Returns: 'OK: no issues' or severity-tagged issues (ERROR/WARN) with file:line:token."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._lint_scene_refs_body(
        path=path,
        snippet=snippet,
    )


tools.expect('lint_ugui', 'RO', "Diagnose uGUI problems: missing EventSystem, Canvas without GraphicRaycaster. Use when clicks miss or UI appears broken.", (
    ('root', ostr, None),
))


@tools.provide
async def lint_ugui(
    root: ostr = None,
) -> str:
    ("Diagnose uGUI problems: missing EventSystem, Canvas without GraphicRaycaster. Use when clicks miss or UI appears broken."
     "\n    Returns compact text: 'ok: 0 issues' or newline-separated warnings."
     "\n    root: scene path to root GameObject to scan (default: scan all loaded scenes)."
     "\n    "
    )
    return await _send('lint_ugui', _args(
        root=rt.w_ostr(root),
    ))


tools.expect('lint_uitk', 'RO', "Validate a UXML or USS file for structural errors and broken references", (
    ('path', ostr, None),
    ('fix', obool, None),
))
tools.expect_body('lint_uitk', 'uitk')


@tools.provide
async def lint_uitk(
    path: ostr = None,
    fix: obool = None,
) -> str:
    ("Validate a UXML or USS file for structural errors and broken references"
     "\n    (use `get_compile_errors` for C# compile errors,"
     "\n    use `verify_after_change` for multi-gate scene verification after mutations)."
     "\n    Checks: A1 malformed UXML; A2 broken <Style src>; A3 missing <Template src>;"
     "\n    A4 unnamed interactive elements; A5 duplicate USS selectors; A6 empty USS rules."
     "\n    fix: reserved for compatibility. True is unsupported and never changes the file."
     "\n    path: Assets/ path to UXML or USS file."
    )
    from .. import uitk as _biome_body_mod
    return await _biome_body_mod._lint_uitk_body(
        path=path,
        fix=fix,
    )


tools.expect('list_connections', 'RO', "List Unity connection status.", (
))
tools.expect_body('list_connections', 'connection')


@tools.provide
async def list_connections(
) -> str:
    ("List Unity connection status."
    )
    from .. import connection as _biome_body_mod
    return await _biome_body_mod._list_connections_body(
    )


tools.expect('list_events', 'RO', "Read persistent listeners on a UnityEvent field. Use after wire_event to verify.", (
    ('path', str),
    ('component', str),
    ('event', str),
))


@tools.provide
async def list_events(
    path: str,
    component: str,
    event: str,
) -> str:
    ("Read persistent listeners on a UnityEvent field. Use after wire_event to verify."
     "\n    Returns listener details: target path, method name, call state, arg type/value."
     "\n    event: serialized field name — same as wire_event 'event' param (e.g. 'onClick')."
    )
    return await _send('list_events', _args(
        path=rt.w_str(path),
        component=rt.w_str(component),
        event=rt.w_str(event),
    ))


tools.expect('list_skills', 'RO', "List all saved skills with descriptions and usage counts.", (
))
tools.expect_body('list_skills', 'skills')


@tools.provide
async def list_skills(
) -> str:
    ("List all saved skills with descriptions and usage counts."
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._list_skills_body(
    )


tools.expect('list_templates', 'RO', "List available scene templates in .claude/templates/.", (
))
tools.expect_body('list_templates', 'skills')


@tools.provide
async def list_templates(
) -> str:
    ("List available scene templates in .claude/templates/."
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._list_templates_body(
    )


tools.expect('list_test_runs', 'RO', "List recent durable test runs as JSON, newest first.", (
    ('limit', int, 20),
))
tools.expect_body('list_test_runs', 'testing')


@tools.provide
async def list_test_runs(
    limit: int = 20,
) -> str:
    ("List recent durable test runs as JSON, newest first."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._list_test_runs_body(
        limit=limit,
    )


tools.expect('load_session', 'RO', "Load previous session context beside the current hierarchy.", (
))
tools.expect_body('load_session', 'scene')


@tools.provide
async def load_session(
) -> str:
    ("Load previous session context beside the current hierarchy."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._load_session_body(
    )


tools.expect('manage_component', 'RW', "Add or remove a component. Mutates scene. No confirmation required. type: short name (e.g. 'Button') or full namespace (e.g. 'UnityEngine.UI.Button').", (
    ('path', str),
    ('type', str),
    ('action', str),
))
tools.actions('manage_component', (
    ('add', ""),
    ('remove', ""),
))


@tools.provide
async def manage_component(
    path: str,
    type: str,
    action: str,
) -> str:
    ("Add or remove a component. Mutates scene. No confirmation required. type: short name (e.g. 'Button') or full namespace (e.g. 'UnityEngine.UI.Button')."
     "\n    no 'enable'/'disable' — use set_component_property with prop='m_Enabled' for that."
    )
    return await _send('manage_component', _args(
        path=rt.w_str(path),
        type=rt.w_str(type),
        action=rt.w_str(action),
    ))


tools.expect('material', 'RW', "Material asset management (for quick color change use `set_material`). get/set: path (asset) or object_path (scene). slot: material slot index (default 0).", (
    ('action', str),
    ('path', ostr, None),
    ('object_path', ostr, None),
    ('shader', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('source', ostr, None),
    ('targets', ostr, None),
    ('slot', oint, None),
    ('filter', ostr, None),
    ('target', ostr, None),
))
tools.actions('material', (
    ('create', "path+shader"),
    ('get', ""),
    ('set', "target: shared|instance|asset (default shared)"),
    ('copy', "source+targets (comma-sep scene paths)"),
    ('list_properties', ""),
    ('list_slots', "object_path"),
    ('get_errors', "path (shader asset)"),
    ('list_shaders', "filter (optional name filter)"),
    ('set_fields', "path+value (newline-separated prop=val)"),
))


@tools.provide
async def material(
    action: str,
    path: ostr = None,
    object_path: ostr = None,
    shader: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    source: ostr = None,
    targets: ostr = None,
    slot: oint = None,
    filter: ostr = None,
    target: ostr = None,
) -> str:
    ("Material asset management (for quick color change use `set_material`). get/set: path (asset) or object_path (scene). slot: material slot index (default 0)."
    )
    return await _send('material', _args(
        action=rt.w_str(action),
        path=rt.w_ostr(path),
        object_path=rt.w_ostr(object_path),
        shader=rt.w_ostr(shader),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        source=rt.w_ostr(source),
        targets=rt.w_ostr(targets),
        slot=rt.w_oint(slot, raw=True),
        filter=rt.w_ostr(filter),
        target=rt.w_ostr(target),
    ))


tools.expect('material_audit', 'RO', "Material/texture scene-wide audit.", (
    ('action', str, "summary"),
    ('platform', ostr, None),
))
tools.actions('material_audit', (
    ('summary', ""),
    ('materials', ""),
    ('textures', ""),
    ('duplicates', ""),
    ('compression', ""),
    ('recommendations', ""),
))


@tools.provide
async def material_audit(
    action: str = "summary",
    platform: ostr = None,
) -> str:
    ("Material/texture scene-wide audit."
     "\n    platform: Android|iOS|Standalone|Default (for compression check)."
    )
    return await _send('material_audit', _args(
        action=rt.w_str(action),
        platform=rt.w_ostr(platform),
    ))


tools.expect('mcp_status', 'RO', "Compact MCP status: scene, dirty, play/compile state, port, alias count,", (
))
tools.expect_body('mcp_status', 'meta')


@tools.provide
async def mcp_status(
) -> str:
    ("Compact MCP status: scene, dirty, play/compile state, port, alias count,"
     "\n    version — plus Python-side liveness diagnostics (ARC-7 T3) that answer"
     "\n    honestly, never raising, when Unity itself is unreachable."
     "\n    liveness: connected | connected-stalled | waking | reconnecting | domain-reloading | dormant | disconnected | unknown"
    )
    from .. import meta as _biome_body_mod
    return await _biome_body_mod._mcp_status_body(
    )


tools.expect('menu', 'RW', "Execute or list Unity Editor menu items. Note: Edit/ menu items not supported by Unity API.", (
    ('action', str),
    ('path', ostr, None),
))
tools.actions('menu', (
    ('execute', "run menu item by path"),
    ('list', "show sub-items (omit path for all roots)"),
))


@tools.provide
async def menu(
    action: str,
    path: ostr = None,
) -> str:
    ("Execute or list Unity Editor menu items. Note: Edit/ menu items not supported by Unity API."
    )
    return await _send('menu', _args(
        action=rt.w_str(action),
        path=rt.w_ostr(path),
    ))


tools.expect('move_to', 'RW', "[Play Mode] Move character to position and wait for arrival.", (
    ('path', str),
    ('position', str),
    ('timeout', float, 15.0),
))
tools.expect_body('move_to', 'runtime')


@tools.provide
async def move_to(
    path: str,
    position: str,
    timeout: float = 15.0,
) -> str:
    ("[Play Mode] Move character to position and wait for arrival."
     "\n    path: scene path to GO with movement component."
     "\n    position: x,y,z (e.g. '5,0,-3'). Returns 'arrived' or 'blocked'."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._move_to_body(
        path=path,
        position=position,
        timeout=timeout,
    )


tools.expect('navmesh_query', 'RW', "NavMesh queries and management. Bakes or clears NavMesh data for bake/clear actions. No confirmation required. action: sample|path|raycast|bake|status|clear|get_settings|set_settings.", (
    ('action', str),
    ('center', ostr, None),
    ('from_pos', ostr, None),
    ('to', ostr, None),
    ('max_distance', float, 5.0),
    ('area_mask', int, -1),
    ('agentRadius', ofloat, None),
    ('agentHeight', ofloat, None),
    ('agentClimb', ofloat, None),
    ('agentSlope', ofloat, None),
))
tools.expect_body('navmesh_query', 'spatial')


@tools.provide
async def navmesh_query(
    action: str,
    center: ostr = None,
    from_pos: ostr = None,
    to: ostr = None,
    max_distance: float = 5.0,
    area_mask: int = -1,
    agentRadius: ofloat = None,
    agentHeight: ofloat = None,
    agentClimb: ofloat = None,
    agentSlope: ofloat = None,
) -> str:
    ("NavMesh queries and management. Bakes or clears NavMesh data for bake/clear actions. No confirmation required. action: sample|path|raycast|bake|status|clear|get_settings|set_settings."
     "\n    sample: find nearest walkable point to center."
     "\n    path: calculate path from from_pos to to."
     "\n    raycast: NavMesh raycast from from_pos toward to."
     "\n    bake: build NavMesh (NavMeshSurface components or legacy NavMeshBuilder)."
     "\n    status: triangulation stats (triangles, vertices, areas)."
     "\n    clear: remove all baked NavMesh data."
     "\n    get_settings: list all NavMesh agent type settings."
     "\n    set_settings: update NavMeshSurface agent params (agentRadius/agentHeight/agentClimb/agentSlope)."
    )
    from .. import spatial as _biome_body_mod
    return await _biome_body_mod._navmesh_query_body(
        action=action,
        center=center,
        from_pos=from_pos,
        to=to,
        max_distance=max_distance,
        area_mask=area_mask,
        agentRadius=agentRadius,
        agentHeight=agentHeight,
        agentClimb=agentClimb,
        agentSlope=agentSlope,
    )


tools.expect('object_diff', 'RO', "Diff two GameObjects (components, properties, children). Cross-scene: 'SceneA:/Alice'.", (
    ('path_a', str),
    ('path_b', str),
))


@tools.provide
async def object_diff(
    path_a: str,
    path_b: str,
) -> str:
    ("Diff two GameObjects (components, properties, children). Cross-scene: 'SceneA:/Alice'."
    )
    return await _send('object_diff', _args(
        path_a=rt.w_str(path_a),
        path_b=rt.w_str(path_b),
    ))


tools.expect('package', 'RW', "Package manager. Adds or removes packages. No confirmation required.", (
    ('action', str),
    ('name', ostr, None),
    ('version', ostr, None),
    ('query', ostr, None),
))
tools.actions('package', (
    ('list', "all installed packages"),
    ('search', "query required"),
    ('add', "name required, version optional"),
    ('remove', "name required"),
))


@tools.provide
async def package(
    action: str,
    name: ostr = None,
    version: ostr = None,
    query: ostr = None,
) -> str:
    ("Package manager. Adds or removes packages. No confirmation required."
    )
    return await _send('package', _args(
        action=rt.w_str(action),
        name=rt.w_ostr(name),
        version=rt.w_ostr(version),
        query=rt.w_ostr(query),
    ))


tools.expect('particle', 'RW', "Particle System. module=main|emission|shape|colorOverLifetime|sizeOverLifetime|velocityOverLifetime|noise|renderer|trails|collision|rotationOverLifetime. preset: fire|smoke|sparks|rain|snow|explosion|magic|dust|blood|trail.", (
    ('action', str),
    ('path', str),
    ('name', ostr, None),
    ('module', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('preset', ostr, None),
))
tools.actions('particle', (
    ('get', ""),
    ('create', ""),
    ('set', ""),
    ('apply', ""),
    ('play', ""),
    ('stop', ""),
    ('pause', ""),
))


@tools.provide
async def particle(
    action: str,
    path: str,
    name: ostr = None,
    module: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    preset: ostr = None,
) -> str:
    ("Particle System. module=main|emission|shape|colorOverLifetime|sizeOverLifetime|velocityOverLifetime|noise|renderer|trails|collision|rotationOverLifetime. preset: fire|smoke|sparks|rain|snow|explosion|magic|dust|blood|trail."
    )
    return await _send('particle', _args(
        action=rt.w_str(action),
        path=rt.w_str(path),
        name=rt.w_ostr(name),
        module=rt.w_ostr(module),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        preset=rt.w_ostr(preset),
    ))


tools.expect('permission_prompt', 'RO', "Handle Claude permission prompts via MCP.", (
    ('tool_name', str),
    ('input', Any),
    ('tool_use_id', str),
))
tools.expect_body('permission_prompt', 'permission_prompt_tool')


@tools.provide
async def permission_prompt(
    tool_name: str,
    input: Any,
    tool_use_id: str,
) -> str:
    ("Handle Claude permission prompts via MCP."
     "\n    Registered as --permission-prompt-tool so Claude routes all permission"
     "\n    checks here instead of blocking on stdin."
    )
    from .. import permission_prompt_tool as _biome_body_mod
    return await _biome_body_mod._permission_prompt_body(
        tool_name=tool_name,
        input=input,
        tool_use_id=tool_use_id,
    )


tools.expect('ping_object', 'RO', "Highlight object in Hierarchy and Project, and select it.", (
    ('path', str),
)
, session=True)


@tools.provide
async def ping_object(
    path: str,
) -> str:
    ("Highlight object in Hierarchy and Project, and select it."
    )
    return await _send('ping_object', _args(
        path=rt.w_str(path),
    ))


tools.expect('prefab', 'RW', "Prefab. Creates or modifies prefab assets. No confirmation required.", (
    ('action', str),
    ('path', ostr, None),
    ('asset_path', ostr, None),
    ('base_path', ostr, None),
    ('variant_path', ostr, None),
    ('component', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('add_component', ostr, None),
    ('remove_component', ostr, None),
    ('recursive', bool, False),
    ('mode', ostr, None),
    ('scope', ostr, None),
    ('format', ostr, None),
    ('parent', ostr, None),
    ('child_path', ostr, None),
))
tools.actions('prefab', (
    ('save', "path (scene) + asset_path [+ mode: new|overwrite (default)]"),
    ('create_variant', "base_path + variant_path"),
    ('instantiate', "asset_path (instantiate prefab into active scene)"),
    ('apply', ""),
    ('revert', "scope: object (default)|children"),
    ('get_overrides', "format: text (default)|structured"),
    ('unpack', ""),
    ('edit', "asset_path + component + prop + value (set a property); or asset_path + add_component/remove_component (manage components)"),
))


@tools.provide
async def prefab(
    action: str,
    path: ostr = None,
    asset_path: ostr = None,
    base_path: ostr = None,
    variant_path: ostr = None,
    component: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    add_component: ostr = None,
    remove_component: ostr = None,
    recursive: bool = False,
    mode: ostr = None,
    scope: ostr = None,
    format: ostr = None,
    parent: ostr = None,
    child_path: ostr = None,
) -> str:
    ("Prefab. Creates or modifies prefab assets. No confirmation required."
    )
    return await _send('prefab', _args(
        action=rt.w_str(action),
        path=rt.w_ostr(path),
        asset_path=rt.w_ostr(asset_path),
        base_path=rt.w_ostr(base_path),
        variant_path=rt.w_ostr(variant_path),
        component=rt.w_ostr(component),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        add_component=rt.w_ostr(add_component),
        remove_component=rt.w_ostr(remove_component),
        recursive=rt.w_bool(recursive, False),
        mode=rt.w_ostr(mode),
        scope=rt.w_ostr(scope),
        format=rt.w_ostr(format),
        parent=rt.w_ostr(parent),
        child_path=rt.w_ostr(child_path),
    ))


tools.expect('profile', 'RW', "Profile CPU/GPU/memory over time.", (
    ('action', str),
    ('duration', float, 5.0),
    ('session', str, ""),
    ('compare_with', str, ""),
    ('focus', str, ""),
    ('mode', str, "burst"),
    ('threshold_ms', float, 33.3),
))
tools.actions('profile', (
    ('start', ""),
    ('stop', ""),
    ('status', ""),
    ('analyze', "narrow output to gc|rendering|physics|cpu"),
    ('compare', ""),
    ('list_sessions', ""),
))
tools.expect_body('profile', 'profiling')


@tools.provide
async def profile(
    action: str,
    duration: float = 5.0,
    session: str = "",
    compare_with: str = "",
    focus: str = "",
    mode: str = "burst",
    threshold_ms: float = 33.3,
) -> str:
    ("Profile CPU/GPU/memory over time."
     "\n    mode: burst (auto-stop after duration) | manual (explicit stop) | triggered (on spike)"
    )
    from .. import profiling as _biome_body_mod
    return await _biome_body_mod._profile_body(
        action=action,
        duration=duration,
        session=session,
        compare_with=compare_with,
        focus=focus,
        mode=mode,
        threshold_ms=threshold_ms,
    )


tools.expect('project_settings', 'RW_IDEM', "Project settings. Modifies project settings when action=set. No confirmation required. action: get|set. target: tags|layers|sorting_layers|quality|physics|time|player|graphics|audio|input.", (
    ('action', str),
    ('target', str),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('index', oint, None),
    ('build_target', ostr, None),
))


@tools.provide
async def project_settings(
    action: str,
    target: str,
    prop: ostr = None,
    value: ostr = None,
    index: oint = None,
    build_target: ostr = None,
) -> str:
    ("Project settings. Modifies project settings when action=set. No confirmation required. action: get|set. target: tags|layers|sorting_layers|quality|physics|time|player|graphics|audio|input."
     "\n    tags set: prop=remove value=<tag> to remove; else adds."
     "\n    quality set prop=currentLevel: calls SetQualityLevel()."
     "\n    player set prop=ScriptingBackend: needs build_target (Standalone|iOS|Android|etc) + value (Mono2x|IL2CPP)."
    )
    return await _send('project_settings', _args(
        action=rt.w_str(action),
        target=rt.w_str(target),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        index=rt.w_oint(index, raw=True),
        build_target=rt.w_ostr(build_target),
    ))


tools.expect('query_state', 'RO', "[Play Mode] Snapshot multiple game values in one call.", (
    ('queries', str),
))


@tools.provide
async def query_state(
    queries: str,
) -> str:
    ("[Play Mode] Snapshot multiple game values in one call."
     "\n    queries: comma-separated 'path|component|field_or_method' triplets."
     "\n    Example: query_state('/GridPlayer|GridPlayer|Score,/GridPlayer|GridPlayer|PosX')"
    )
    return await _send('query_state', _args(
        queries=rt.w_str(queries),
    ))


tools.expect('recompile', 'RW', "Trigger Unity to reimport C# scripts. Returns immediately; use await_compile to block until done.", (
))


@tools.provide
async def recompile(
) -> str:
    ("Trigger Unity to reimport C# scripts. Returns immediately; use await_compile to block until done."
    )
    return await _send('recompile', _args(
    ))


tools.expect('reconnect_unity', 'RO', "Reconnect to Unity. Port 0 or omitted = auto-discover from port files.", (
    ('port', int, 0),
    ('ctx', Any, None),
)
, session=True)
tools.expect('references', 'RW', "References.", (
    ('action', str),
    ('path', str),
    ('children', bool, False),
    ('depth', int, 1),
    ('source', ostr, None),
    ('target', ostr, None),
    ('mappings', ostr, None),
))
tools.actions('references', (
    ('get', "outgoing refs"),
    ('find_to', "reverse search"),
    ('remap', "remap refs"),
))


@tools.provide
async def references(
    action: str,
    path: str,
    children: bool = False,
    depth: int = 1,
    source: ostr = None,
    target: ostr = None,
    mappings: ostr = None,
) -> str:
    ("References."
    )
    return await _send('references', _args(
        action=rt.w_str(action),
        path=rt.w_str(path),
        children=rt.w_bool(children, False),
        depth=rt.w_int(depth, 1, raw=True),
        source=rt.w_ostr(source),
        target=rt.w_ostr(target),
        mappings=rt.w_ostr(mappings),
    ))


tools.expect('region_clear', 'RW', "Delete (or preview) all objects whose XZ pivot is inside the polygon region. Deletes scene objects when dry_run=False. No confirmation required.", (
    ('vertices', str),
    ('dry_run', bool, True),
    ('filter', ostr, None),
    ('cap', int, 50),
))
tools.expect_body('region_clear', 'spatial')


@tools.provide
async def region_clear(
    vertices: str,
    dry_run: bool = True,
    filter: ostr = None,
    cap: int = 50,
) -> str:
    ("Delete (or preview) all objects whose XZ pivot is inside the polygon region. Deletes scene objects when dry_run=False. No confirmation required."
     "\n    vertices: CSV polygon 'x1,z1;x2,z2;...' (>=3 pairs)."
     "\n    dry_run: True = list objects that WOULD be deleted (safe default). False = delete them."
     "\n    filter: optional name-pattern substring; only matching objects are affected."
     "\n    cap: max objects processed (default 50, hard max 200)."
    )
    from .. import spatial as _biome_body_mod
    return await _biome_body_mod._region_clear_body(
        vertices=vertices,
        dry_run=dry_run,
        filter=filter,
        cap=cap,
    )


tools.expect('release_smoke', 'RO', "Run release readiness checks: status, aliases, compile. Returns PASS/FAIL summary.", (
))
tools.expect_body('release_smoke', 'meta')


@tools.provide
async def release_smoke(
) -> str:
    ("Run release readiness checks: status, aliases, compile. Returns PASS/FAIL summary."
    )
    from .. import meta as _biome_body_mod
    return await _biome_body_mod._release_smoke_body(
    )


tools.expect('rename_node', 'RW_IDEM', "Rename a GameObject. Returns new scene path after rename.", (
    ('path', str),
    ('name', str),
))


@tools.provide
async def rename_node(
    path: str,
    name: str,
) -> str:
    ("Rename a GameObject. Returns new scene path after rename."
     "\n    path: current scene path, &ref (e.g. &1) or $hexId (legacy), #instanceID (legacy). name: new name (non-empty)."
     "\n    Note: all subsequent MCP calls must use the new path."
    )
    return await _send('rename_node', _args(
        path=rt.w_str(path),
        name=rt.w_str(name),
    ))


tools.expect('render_analyze', 'RO', "Rendering analysis.", (
    ('action', str),
    ('path', ostr, None),
    ('detail', str, "brief"),
    ('baseline_id', ostr, None),
    ('max_events', oint, None),
))
tools.actions('render_analyze', (
    ('stats', "draw calls, batches, tris, verts, set-pass from UnityStats"),
    ('materials', ""),
    ('shaders', ""),
    ('overdraw', ""),
    ('audit', "full rendering health check (all sections, brief)"),
    ('compare', "diff against last baseline snapshot"),
    ('batching', "SRP Batcher / static / dynamic / GPU instancing analysis"),
    ('lights', ""),
    ('shadow_audit', ""),
    ('probe_audit', ""),
    ('light_optimize', ""),
    ('frame_debug', "per-draw-call data via FrameDebugger reflection (pauses rendering briefly)"),
))


@tools.provide
async def render_analyze(
    action: str,
    path: ostr = None,
    detail: str = "brief",
    baseline_id: ostr = None,
    max_events: oint = None,
) -> str:
    ("Rendering analysis."
     "\n    detail: brief (default) | full.  path: optional subtree root."
    )
    return await _send('render_analyze', _args(
        action=rt.w_str(action),
        path=rt.w_ostr(path),
        detail=rt.w_str(detail),
        baseline_id=rt.w_ostr(baseline_id),
        max_events=rt.w_oint(max_events, raw=True),
    ))


tools.expect('resolve_scene_refs', 'RO', "Read-only scene reference resolver.", (
    ('refs', str),
    ('fields', ostr, None),
))


@tools.provide
async def resolve_scene_refs(
    refs: str,
    fields: ostr = None,
) -> str:
    ("Read-only scene reference resolver."
     "\n    refs: comma-separated list of $alias, /path, or t:Type tokens."
     "\n    fields: optional comma-separated field names to check existence on matched component."
     "\n    Returns one tab-aligned line per ref: OK|MISS|AMB + path + details."
    )
    return await _send('resolve_scene_refs', _args(
        refs=rt.w_str(refs),
        fields=rt.w_ostr(fields),
    ))


tools.expect('resolve_test_request', 'RO', "Resolve a possibly lost start ACK without dispatching another test run.", (
    ('request_id', str),
))
tools.expect_body('resolve_test_request', 'testing')


@tools.provide
async def resolve_test_request(
    request_id: str,
) -> str:
    ("Resolve a possibly lost start ACK without dispatching another test run."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._resolve_test_request_body(
        request_id=request_id,
    )


tools.expect('resolve_tool_schema', 'RO', "Return full parameter schemas for deferred tools. tools=comma-separated names.", (
    ('tools', str),
))
tools.expect_body('resolve_tool_schema', 'meta')


@tools.provide
async def resolve_tool_schema(
    tools: str,
) -> str:
    ("Return full parameter schemas for deferred tools. tools=comma-separated names."
    )
    from .. import meta as _biome_body_mod
    return await _biome_body_mod._resolve_tool_schema_body(
        tools=tools,
    )


tools.expect('run_playtest', 'RW', "[Play Mode] Execute a playtest DSL script. Returns structured report (for NUnit tests, use `run_tests`).", (
    ('script', ostr, None),
    ('timeout', float, 120.0),
    ('abort_on_fail', bool, False),
    ('defs', ostr, None),
    ('path', ostr, None),
    ('snapshot_on_failure', bool, False),
    ('fresh', bool, False),
    ('before_hook', ostr, None),
    ('after_hook', ostr, None),
    ('format', str, "text"),
))
tools.expect_body('run_playtest', 'runtime')


@tools.provide
async def run_playtest(
    script: ostr = None,
    timeout: float = 120.0,
    abort_on_fail: bool = False,
    defs: ostr = None,
    path: ostr = None,
    snapshot_on_failure: bool = False,
    fresh: bool = False,
    before_hook: ostr = None,
    after_hook: ostr = None,
    format: str = "text",
) -> str:
    ("[Play Mode] Execute a playtest DSL script. Returns structured report (for NUnit tests, use `run_tests`)."
     "\n    Commands: MOVE TO x,y,z | WAIT n | WAIT_UNTIL query op value | ASSERT query op value |"
     "\n    ASSERT_CONSOLE_CLEAN [IGNORE \"pat\"] | SNAPSHOT queries | INVOKE path comp method args |"
     "\n    SET path comp field value | LOG msg | TIMESCALE n | ASSERT_CONSERVED SUM a+b OVER t |"
     "\n    ASSERT_CTA VISIBLE|CLICKABLE | VAL name query | TELEPORT path x,y,z |"
     "\n    ASSERT_BATCH...END | ASSERT_NEAR pathA pathB dist | INVARIANT query op value |"
     "\n    SIMULATE name [DURATION n] [TIMESCALE n] | MONITOR name | TRACE_FLOW FROM a TO b FIELD f |"
     "\n    CAPTURE label query | ASSERT_CAPTURED label INCREASED|DECREASED."
     "\n    defs: inline VAL definitions prepended to script."
     "\n    abort_on_fail=True: stop after the first failed step or automatic console failure; skip all remaining steps including teardown."
     "\n    format=\"json\": return the canonical step-ledger receipt instead of the legacy text report; skips compression/summarization."
     "\n    Non-pass outcomes (fail/aborted/malformed/empty) raise ToolError with the full report text (both sync and async routes)."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._run_playtest_body(
        script=script,
        timeout=timeout,
        abort_on_fail=abort_on_fail,
        defs=defs,
        path=path,
        snapshot_on_failure=snapshot_on_failure,
        fresh=fresh,
        before_hook=before_hook,
        after_hook=after_hook,
        format=format,
    )


tools.expect('run_playtest_suite', 'RW', "Run multiple .playtest files sequentially and return a compact matrix.", (
    ('pattern', ostr, None),
    ('suite_path', ostr, None),
    ('timeout_per_test', float, 120.0),
    ('stop_on_fail', bool, False),
    ('stop_after', bool, True),
    ('auto_play', bool, False),
    ('restart_between', bool, False),
    ('suite_timeout', float, 300.0),
    ('tag', ostr, None),
))
tools.expect_body('run_playtest_suite', 'runtime')


@tools.provide
async def run_playtest_suite(
    pattern: ostr = None,
    suite_path: ostr = None,
    timeout_per_test: float = 120.0,
    stop_on_fail: bool = False,
    stop_after: bool = True,
    auto_play: bool = False,
    restart_between: bool = False,
    suite_timeout: float = 300.0,
    tag: ostr = None,
) -> str:
    ("Run multiple .playtest files sequentially and return a compact matrix."
     "\n    Side effects: auto_play/restart_between may enter or restart Play Mode;"
     "\n    stop_after exits Play Mode. No confirmation is requested."
     "\n    pattern: glob pattern (e.g. 'Playtests/*.playtest'), comma-separated list,"
     "\n             or newline-separated list of project-relative paths."
     "\n    suite_path: absolute path to a .suite file (lines = project-relative .playtest paths, # = comment)."
     "\n    Exactly one of pattern or suite_path must be provided."
     "\n    stop_on_fail=True: abort suite after first failure."
     "\n    stop_after=True: exit Play Mode when suite completes."
     "\n    auto_play=True: enter Play Mode automatically if not already playing."
     "\n    restart_between=True: stop+play between each file to reset runtime state;"
     "\n    with auto_play=True, also resets an already-running editor before file one."
     "\n    suite_timeout: total suite wall-clock deadline in seconds (default 300s)."
     "\n    tag: only run files whose `# @tags` header (space-separated) includes this"
     "\n    tag; matches after pattern/suite_path resolution. A tag that matches zero"
     "\n    files fails closed (same shape as an empty pattern/suite match), it never"
     "\n    silently runs the unfiltered set."
     "\n    Lifecycle commands must return successfully and reach their observed state."
     "\n    A failed transition stops the suite and is reported as a failed row."
     "\n    Empty matches return a failing SUITE: 0/0 report."
     "\n    Output: SUITE: X/Y passed (Zs) terminal:true play_stopped:true/false + per-file lines."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._run_playtest_suite_body(
        pattern=pattern,
        suite_path=suite_path,
        timeout_per_test=timeout_per_test,
        stop_on_fail=stop_on_fail,
        stop_after=stop_after,
        auto_play=auto_play,
        restart_between=restart_between,
        suite_timeout=suite_timeout,
        tag=tag,
    )


tools.expect('run_tests', 'RW_IDEM', "Dispatch Unity tests and return their durable identity immediately.", (
    ('mode', str, "EditMode"),
    ('filter', ostr, None),
    ('request_id', ostr, None),
    ('assemblies', ostr, None),
    ('categories', ostr, None),
    ('group', ostr, None),
    ('tests', ostr, None),
))
tools.expect_body('run_tests', 'testing')


@tools.provide
async def run_tests(
    mode: str = "EditMode",
    filter: ostr = None,
    request_id: ostr = None,
    assemblies: ostr = None,
    categories: ostr = None,
    group: ostr = None,
    tests: ostr = None,
) -> str:
    ("Dispatch Unity tests and return their durable identity immediately."
     "\n    A successful response is"
     "\n    ``tests-started|request_id=...|run_id=...|utf_guid=...|state=dispatched``."
     "\n    If transport fails after dispatch may have happened, the result is"
     "\n    ``START-UNKNOWN`` with the same request_id; resolve it instead of retrying"
     "\n    with a new identity."
     "\n    assemblies/categories/tests: comma-separated selection lists narrowing"
     "\n    the run (assembly names, NUnit categories, fully-qualified test names)."
     "\n    group: a named test group to restrict the run to."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._run_tests_body(
        mode=mode,
        filter=filter,
        request_id=request_id,
        assemblies=assemblies,
        categories=categories,
        group=group,
        tests=tests,
    )


tools.expect('run_tests_wait', 'RW', "Dispatch tests and wait for the exact run to become terminal. Dispatches test run. No confirmation required.", (
    ('mode', str, "EditMode"),
    ('filter', str, ""),
    ('timeout', float, 900.0),
    ('poll_interval', float, 5.0),
    ('request_id', ostr, None),
))
tools.expect_body('run_tests_wait', 'testing')


@tools.provide
async def run_tests_wait(
    mode: str = "EditMode",
    filter: str = "",
    timeout: float = 900.0,
    poll_interval: float = 5.0,
    request_id: ostr = None,
) -> str:
    ("Dispatch tests and wait for the exact run to become terminal. Dispatches test run. No confirmation required."
     "\n    Transport failures and domain reloads do not erase the last snapshot. A"
     "\n    caller timeout is observational only: it returns ``TIMEOUT`` with request,"
     "\n    run and snapshot data and never marks the Unity run complete."
     "\n    on_timeout: result starts with TIMEOUT|request_id=...|run_id=... — use run_id to resume polling via get_test_run without re-dispatching."
    )
    from .. import testing as _biome_body_mod
    return await _biome_body_mod._run_tests_wait_body(
        mode=mode,
        filter=filter,
        timeout=timeout,
        poll_interval=poll_interval,
        request_id=request_id,
    )


tools.expect('runtime_snapshot', 'RO', "Snapshot all runtime objects of a given component type. Returns per-object field dump.", (
    ('type', str),
    ('name', ostr, None),
    ('component', ostr, None),
    ('compress', bool, False),
))


@tools.provide
async def runtime_snapshot(
    type: str,
    name: ostr = None,
    component: ostr = None,
    compress: bool = False,
) -> str:
    ("Snapshot all runtime objects of a given component type. Returns per-object field dump."
     "\n    type: component type name (e.g. 'Rigidbody', 'EnemyController')."
     "\n    name: optional name substring filter."
     "\n    component: component type to serialize (defaults to type)."
     "\n    compress: strip default-value fields to reduce response size."
    )
    return await _send('runtime_snapshot', _args(
        type=rt.w_str(type),
        name=rt.w_ostr(name),
        component=rt.w_ostr(component),
        compress=rt.w_bool(compress, False),
    ))


tools.expect('save_session', 'RW', "Save current scene state to .claude/session-context.json for cold-start recovery.", (
))
tools.expect_body('save_session', 'scene')


@tools.provide
async def save_session(
) -> str:
    ("Save current scene state to .claude/session-context.json for cold-start recovery."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._save_session_body(
    )


tools.expect('save_skill', 'RW', "Save a learned skill (C# code or batch commands) for reuse across sessions.", (
    ('name', str),
    ('description', str),
    ('code', str),
))
tools.expect_body('save_skill', 'skills')


@tools.provide
async def save_skill(
    name: str,
    description: str,
    code: str,
) -> str:
    ("Save a learned skill (C# code or batch commands) for reuse across sessions."
     "\n    name: skill identifier. description: what it does. code: C# or batch commands."
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._save_skill_body(
        name=name,
        description=description,
        code=code,
    )


tools.expect('save_template', 'RW_IDEM', "Save C# code as a reusable scene template in .claude/templates/.", (
    ('name', str),
    ('code', str),
))
tools.expect_body('save_template', 'skills')


@tools.provide
async def save_template(
    name: str,
    code: str,
) -> str:
    ("Save C# code as a reusable scene template in .claude/templates/."
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._save_template_body(
        name=name,
        code=code,
    )


tools.expect('scan_scene', 'RO', "Scene infrastructure scan: colliders, triggers, audio, lights, rigidbody, canvas, nav. Coverage stats.", (
))


@tools.provide
async def scan_scene(
) -> str:
    ("Scene infrastructure scan: colliders, triggers, audio, lights, rigidbody, canvas, nav. Coverage stats."
    )
    return await _send('scan_scene', _args(
    ))


tools.expect('scene', 'DEL', "Scene management.", (
    ('action', str),
    ('path', ostr, None),
    ('scene', ostr, None),
    ('include_unsaved', bool, True),
))
tools.actions('scene', (
    ('new', ""),
    ('open', ""),
    ('save', ""),
    ('discard', ""),
    ('open_additive', ""),
    ('close', ""),
    ('set_active', ""),
    ('list', ""),
    ('save_copy', "writes current dirty state to path as backup; active scene reference unchanged"),
))
tools.expect_body('scene', 'scene')


@tools.provide
async def scene(
    action: str,
    path: ostr = None,
    scene: ostr = None,
    include_unsaved: bool = True,
) -> str:
    ("Scene management."
     "\n    path: required for open/open_additive/close/set_active/save_copy. For save,"
     "\n    omit it to save to the current path; an untitled scene requires a path."
     "\n    scene: save/discard/save_copy target when multiple scenes loaded (identifies by name)."
     "\n    include_unsaved: always True — save_copy always captures current in-memory state."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._scene_body(
        action=action,
        path=path,
        scene=scene,
        include_unsaved=include_unsaved,
    )


tools.expect('scene_change_plan', 'RW', "Pre-flight + plan for safe scene edit.", (
    ('goal', str),
    ('targets', str, ""),
    ('dry_run', bool, False),
))
tools.expect_body('scene_change_plan', 'transaction')


@tools.provide
async def scene_change_plan(
    goal: str,
    targets: str = "",
    dry_run: bool = False,
) -> str:
    ("Pre-flight + plan for safe scene edit."
     "\n    1. Check Play Mode — reject if playing (mutations blocked)"
     "\n    2. Check compile clean"
     "\n    3. Check console for errors"
     "\n    4. Resolve targets via resolve_scene_refs"
     "\n    5. Take checkpoint"
     "\n    6. Return plan_id + baseline status"
    )
    from .. import transaction as _biome_body_mod
    return await _biome_body_mod._scene_change_plan_body(
        goal=goal,
        targets=targets,
        dry_run=dry_run,
    )


tools.expect('scene_diff', 'RO', "Compare scene with last snapshot. First call saves snapshot. Returns diff: added/removed lines.", (
))


@tools.provide
async def scene_diff(
) -> str:
    ("Compare scene with last snapshot. First call saves snapshot. Returns diff: added/removed lines."
    )
    return await _send('scene_diff', _args(
    ))


tools.expect('scene_environment', 'RW', "Read/write scene environment: ambient light, fog, skybox, reflections.", (
    ('action', str, "get"),
    ('prop', ostr, None),
    ('value', ostr, None),
))
tools.actions('scene_environment', (
    ('get', ""),
    ('set', "requires prop and value"),
))


@tools.provide
async def scene_environment(
    action: str = "get",
    prop: ostr = None,
    value: ostr = None,
) -> str:
    ("Read/write scene environment: ambient light, fog, skybox, reflections."
     "\n    Props: ambientMode, ambientLight, ambientIntensity, ambientSkyColor, ambientEquatorColor,"
     "\n    ambientGroundColor, fog, fogColor, fogMode, fogDensity, fogStartDistance, fogEndDistance,"
     "\n    reflectionIntensity, reflectionBounces, subtractiveShadowColor, defaultReflectionResolution."
    )
    return await _send('scene_environment', _args(
        action=rt.w_str(action),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
    ))


tools.expect('scene_health', 'RO', "Scene hierarchy/health audit.", (
    ('focus', str, "all"),
))


@tools.provide
async def scene_health(
    focus: str = "all",
) -> str:
    ("Scene hierarchy/health audit."
     "\n    focus: all | hierarchy | naming | duplicates | origins | missing | empty | disabled"
     "\n    Returns severity-tagged findings: CRITICAL/WARNING/INFO/OK per check."
    )
    return await _send('scene_health', _args(
        focus=rt.w_str(focus),
    ))


tools.expect('screenshot', 'RW', "Capture screenshot (file path); describe= -> Haiku text (15-100x fewer tokens), raw=True forces path.", (
    ('width', int, 640),
    ('height', int, 480),
    ('camera', ostr, None),
    ('path', ostr, None),
    ('output_path', ostr, None),
    ('describe', ostr, None),
    ('raw', bool, False),
    ('zoom', ofloat, None),
    ('angles', ostr, None),
    ('supersample', oint, None),
    ('offset', ostr, None),
    ('fixed_size', ofloat, None),
    ('highlight', ostr, None),
    ('show_colliders', obool, None),
    ('angle', ostr, None),
    ('annotation_id', ostr, None),
))
tools.expect_body('screenshot', 'screenshot')


@tools.provide
async def screenshot(
    width: int = 640,
    height: int = 480,
    camera: ostr = None,
    path: ostr = None,
    output_path: ostr = None,
    describe: ostr = None,
    raw: bool = False,
    zoom: ofloat = None,
    angles: ostr = None,
    supersample: oint = None,
    offset: ostr = None,
    fixed_size: ofloat = None,
    highlight: ostr = None,
    show_colliders: obool = None,
    angle: ostr = None,
    annotation_id: ostr = None,
) -> str:
    ("Capture screenshot (file path); describe= -> Haiku text (15-100x fewer tokens), raw=True forces path."
     "\n    camera: scene_view|scene_view_frame|multi_view|single_view|overview|overview_game. angle (single_view): front|left|top|iso|ex,ey,ez."
     "\n    zoom: higher=closer. angles: per-view Euler \"ex,ey,ez|...\" (_=skip). supersample 1-4. offset/fixed_size: framing."
     "\n    highlight: paths[:#RRGGBB] for bbox. show_colliders: wireframes."
     "\n    annotation_id: frame + highlight annotation by id (auto sets camera=annotation_frame)."
     "\n    warn:ScreenSpaceOverlay canvas not captured in Edit Mode (bypasses camera pipeline)."
     "\n    Workarounds: switch to ScreenSpace-Camera, use Play Mode, or camera=scene_view."
    )
    from .. import screenshot as _biome_body_mod
    return await _biome_body_mod._screenshot_body(
        width=width,
        height=height,
        camera=camera,
        path=path,
        output_path=output_path,
        describe=describe,
        raw=raw,
        zoom=zoom,
        angles=angles,
        supersample=supersample,
        offset=offset,
        fixed_size=fixed_size,
        highlight=highlight,
        show_colliders=show_colliders,
        angle=angle,
        annotation_id=annotation_id,
    )


tools.expect('screenshot_baseline', 'RW', "Save screenshot as baseline for visual regression. name: file-safe identifier.", (
    ('name', str, "default"),
    ('width', int, 640),
    ('height', int, 480),
    ('camera', ostr, None),
))
tools.expect_body('screenshot_baseline', 'scene')


@tools.provide
async def screenshot_baseline(
    name: str = "default",
    width: int = 640,
    height: int = 480,
    camera: ostr = None,
) -> str:
    ("Save screenshot as baseline for visual regression. name: file-safe identifier."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._screenshot_baseline_body(
        name=name,
        width=width,
        height=height,
        camera=camera,
    )


tools.expect('screenshot_compare', 'RW', "Compare current screenshot with saved baseline.", (
    ('name', str, "default"),
    ('width', int, 640),
    ('height', int, 480),
    ('camera', ostr, None),
    ('mode', str, "auto"),
    ('question', ostr, None),
))
tools.expect_body('screenshot_compare', 'scene')


@tools.provide
async def screenshot_compare(
    name: str = "default",
    width: int = 640,
    height: int = 480,
    camera: ostr = None,
    mode: str = "auto",
    question: ostr = None,
) -> str:
    ("Compare current screenshot with saved baseline."
     "\n    mode: auto (pixel->escalate), pixel (local), structural (general),"
     "\n          targeted (needs question=), ui_layout|animation|color|position|regression."
     "\n    Model-assisted modes require configured sampling. Cached by image hashes."
    )
    from .. import scene as _biome_body_mod
    return await _biome_body_mod._screenshot_compare_body(
        name=name,
        width=width,
        height=height,
        camera=camera,
        mode=mode,
        question=question,
    )


tools.expect('scriptable_object', 'RW', "ScriptableObject. get/set: path. set/create fields: \\n-separated prop=value pairs.", (
    ('action', str),
    ('path', ostr, None),
    ('type', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('fields', ostr, None),
    ('filter', ostr, None),
))
tools.actions('scriptable_object', (
    ('create', "type+path[+fields]"),
    ('get', "fields: comma-sep filter"),
    ('set', ""),
    ('list_types', "filter"),
    ('find', "type"),
))


@tools.provide
async def scriptable_object(
    action: str,
    path: ostr = None,
    type: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    fields: ostr = None,
    filter: ostr = None,
) -> str:
    ("ScriptableObject. get/set: path. set/create fields: \\n-separated prop=value pairs."
    )
    return await _send('scriptable_object', _args(
        action=rt.w_str(action),
        path=rt.w_ostr(path),
        type=rt.w_ostr(type),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        fields=rt.w_ostr(fields),
        filter=rt.w_ostr(filter),
    ))


tools.expect('search_scene', 'RO', "Search scene objects. Syntax: name text, t:Component, tag=Tag, layer=N, active=bool. Combine with spaces.", (
    ('query', str),
    ('root', ostr, None),
    ('limit', int, 50),
    ('scene', ostr, None),
))


@tools.provide
async def search_scene(
    query: str,
    root: ostr = None,
    limit: int = 50,
    scene: ostr = None,
) -> str:
    ("Search scene objects. Syntax: name text, t:Component, tag=Tag, layer=N, active=bool. Combine with spaces."
     "\n    root: scope search to subtree (path or None for whole scene)."
     "\n    limit: max results (default 50; 0=unlimited)."
     "\n    scene: filter to a single scene by name (multi-scene only)."
    )
    return await _send('search_scene', _args(
        query=rt.w_str(query),
        root=rt.w_ostr(root),
        limit=rt.w_int(limit, 50),
        scene=rt.w_ostr(scene),
    ))


tools.expect('serialized_field_rename_audit', 'RO', "Audit [SerializeField] rename safety.", (
    ('type', str),
    ('old_field', str),
    ('new_field', str),
    ('include', str, "prefabs,scenes,scriptable_objects"),
))


@tools.provide
async def serialized_field_rename_audit(
    type: str,
    old_field: str,
    new_field: str,
    include: str = "prefabs,scenes,scriptable_objects",
) -> str:
    ("Audit [SerializeField] rename safety."
     "\n    type: fully-qualified or simple component type name (e.g. 'MyNamespace.PlayerStats')."
     "\n    old_field: field name as it exists in serialized assets."
     "\n    new_field: renamed field name in current C# source."
     "\n    include: comma-separated scan targets (prefabs,scenes,scriptable_objects)."
     "\n    Returns: has_formerly_serialized_as, stale_assets, safe_to_remove_attribute, recommended_actions."
    )
    return await _send('serialized_field_rename_audit', _args(
        type=rt.w_str(type),
        old_field=rt.w_str(old_field),
        new_field=rt.w_str(new_field),
        include=rt.w_str(include, "prefabs,scenes,scriptable_objects"),
    ))


tools.expect('set_active', 'RW_IDEM', "Set GameObject active/inactive.", (
    ('path', str),
    ('active', bool),
))


@tools.provide
async def set_active(
    path: str,
    active: bool,
) -> str:
    ("Set GameObject active/inactive."
    )
    return await _send('set_active', _args(
        path=rt.w_str(path),
        active=rt.w_bool(active),
    ))


tools.expect('set_llm_config', 'RW_IDEM', "Override LLM profiles for sampling features. Format: feature:model,turns,timeout,max_tokens (one per line).", (
    ('config', str),
))
tools.expect_body('set_llm_config', 'meta')


@tools.provide
async def set_llm_config(
    config: str,
) -> str:
    ("Override LLM profiles for sampling features. Format: feature:model,turns,timeout,max_tokens (one per line)."
     "\n    Features: visual_verify, screenshot_describe, visual_diff, do_intent, ui_intent, vfx_intent, animator_intent, summarize, distiller."
    )
    from .. import meta as _biome_body_mod
    return await _biome_body_mod._set_llm_config_body(
        config=config,
    )


tools.expect('set_material', 'RW_IDEM', "Set scene object material color (for full asset management use `material`). color: hex (#FF0000). shader: URP/Standard auto.", (
    ('path', str),
    ('color', str),
    ('shader', ostr, None),
))


@tools.provide
async def set_material(
    path: str,
    color: str,
    shader: ostr = None,
) -> str:
    ("Set scene object material color (for full asset management use `material`). color: hex (#FF0000). shader: URP/Standard auto."
    )
    return await _send('set_material', _args(
        path=rt.w_str(path),
        color=rt.w_str(color),
        shader=rt.w_ostr(shader),
    ))


tools.expect('reparent_node', 'RW_IDEM', "Reparent existing GameObject. parent=null → move to scene root. world_position_stays=True (default): preserves world transform. False: stays local to new parent.", (
    ('path', str),
    ('parent', ostr, None),
    ('world_position_stays', bool, True),
))


@tools.provide
async def reparent_node(
    path: str,
    parent: ostr = None,
    world_position_stays: bool = True,
) -> str:
    ("Reparent existing GameObject. parent=null → move to scene root. world_position_stays=True (default): preserves world transform. False: stays local to new parent."
    )
    return await _send('reparent_node', _args(
        path=rt.w_str(path),
        parent=rt.w_ostr(parent),
        world_position_stays=rt.w_bool(world_position_stays, True),
    ))


tools.expect('set_properties', 'RW', "Set multiple properties on ONE object. For multiple objects, use configure_objects instead.", (
    ('path', str),
    ('props', str),
))
tools.expect_body('set_properties', 'autobatch')


@tools.provide
async def set_properties(
    path: str,
    props: str,
) -> str:
    ("Set multiple properties on ONE object. For multiple objects, use configure_objects instead."
     "\n    Format: component.prop=value per line or semicolon-separated."
     "\n    Example: Transform.m_LocalPosition=(1,0,0);Rigidbody.mass=5"
    )
    from .. import autobatch as _biome_body_mod
    return await _biome_body_mod._set_properties_body(
        path=path,
        props=props,
    )


tools.expect('set_component_property', 'RW_IDEM', "Set component property (Edit Mode, SerializedObject — for Play Mode use `invoke_method` or `execute_code`).", (
    ('path', ostr, None),
    ('component', str, ""),
    ('prop', str, ""),
    ('value', Any, None),
    ('dry_run', bool, False),
    ('find_type', ostr, None),
    ('ref_component_type', ostr, None),
))
tools.expect_body('set_component_property', 'objects')


@tools.provide
async def set_component_property(
    path: ostr = None,
    component: str = "",
    prop: str = "",
    value: Any = None,
    dry_run: bool = False,
    find_type: ostr = None,
    ref_component_type: ostr = None,
) -> str:
    ("Set component property (Edit Mode, SerializedObject — for Play Mode use `invoke_method` or `execute_code`)."
     "\n    find_type: component type — bulk-sets prop on all matching objects without specifying paths."
     "\n    For GO rename use rename_node(). ObjectReference: scene path (/Player), asset path (Assets/X.mat), sub-asset (Assets/X.fbx::ClipName), &ref (e.g. &1) or $hexId (legacy), #instanceID (legacy), or 'null'. dry_run=True shows what would change without applying."
     "\n    ref_component_type: when value is a plain scene path and the field expects a specific Component type (e.g. 'BoxCollider'), appends '::TypeName' to the value so C# resolves the correct component. Ignored when value already contains '::'."
     "\n    effects: mutates scene via SerializedObject, creates an undo entry. Verify with get_component after."
    )
    from .. import objects as _biome_body_mod
    return await _biome_body_mod._set_component_property_body(
        path=path,
        component=component,
        prop=prop,
        value=value,
        dry_run=dry_run,
        find_type=find_type,
        ref_component_type=ref_component_type,
    )


tools.expect('set_property_delta', 'RW', "Apply delta to numeric property. delta: +5, -0.5, (+1,2,0). Returns: old → new.", (
    ('path', str),
    ('component', str),
    ('prop', str),
    ('delta', str),
))


@tools.provide
async def set_property_delta(
    path: str,
    component: str,
    prop: str,
    delta: str,
) -> str:
    ("Apply delta to numeric property. delta: +5, -0.5, (+1,2,0). Returns: old → new."
    )
    return await _send('set_property_delta', _args(
        path=rt.w_str(path),
        component=rt.w_str(component),
        prop=rt.w_str(prop),
        delta=rt.w_str(delta),
    ))


tools.expect('set_rect', 'RW_IDEM', "Set RectTransform. anchor: stretch|center|top-left|top-right|bottom-left|bottom-right|etc. pos/size: (x,y). pos3: (x,y,z) sets anchoredPosition3D — use for WorldSpace canvases (wins over pos if both given).", (
    ('path', str),
    ('anchor', ostr, None),
    ('pos', ostr, None),
    ('size', ostr, None),
    ('pivot', ostr, None),
    ('offset_min', ostr, None),
    ('offset_max', ostr, None),
    ('pos3', ostr, None),
))


@tools.provide
async def set_rect(
    path: str,
    anchor: ostr = None,
    pos: ostr = None,
    size: ostr = None,
    pivot: ostr = None,
    offset_min: ostr = None,
    offset_max: ostr = None,
    pos3: ostr = None,
) -> str:
    ("Set RectTransform. anchor: stretch|center|top-left|top-right|bottom-left|bottom-right|etc. pos/size: (x,y). pos3: (x,y,z) sets anchoredPosition3D — use for WorldSpace canvases (wins over pos if both given)."
    )
    return await _send('set_rect', _args(
        path=rt.w_str(path),
        anchor=rt.w_ostr(anchor),
        pos=rt.w_ostr(pos),
        size=rt.w_ostr(size),
        pivot=rt.w_ostr(pivot),
        offset_min=rt.w_ostr(offset_min),
        offset_max=rt.w_ostr(offset_max),
        pos3=rt.w_ostr(pos3),
    ))


tools.expect('set_sibling_index', 'RW', "Set sibling index of a GameObject within its parent. index=0 moves to first child.", (
    ('path', str),
    ('index', int),
))


@tools.provide
async def set_sibling_index(
    path: str,
    index: int,
) -> str:
    ("Set sibling index of a GameObject within its parent. index=0 moves to first child."
    )
    return await _send('set_sibling_index', _args(
        path=rt.w_str(path),
        index=rt.w_int(index),
    ))


tools.expect('setup_objects', 'RW', "Create+configure multiple objects in one call.", (
    ('specs', str),
))
tools.expect_body('setup_objects', 'autobatch')


@tools.provide
async def setup_objects(
    specs: str,
) -> str:
    ("Create+configure multiple objects in one call."
     "\n    One per line: name [primitive=X] [parent=Y] [pos=(x,y,z)] [components=A,B]"
     "\n    Example: NPC1 primitive=Capsule pos=(1,0,0) components=Health"
    )
    from .. import autobatch as _biome_body_mod
    return await _biome_body_mod._setup_objects_body(
        specs=specs,
    )


tools.expect('shader', 'RW', "Read or write shader assets (.shader / .shadergraph). Creates or modifies shader assets. No confirmation required. Use when you need to inspect shader properties, create a new shader from a preset or raw HLSL, change a shader property/keyword, or build/edit a Shader Graph node network.", (
    ('action', str),
    ('path', str),
    ('target', ostr, None),
    ('preset', ostr, None),
    ('code', ostr, None),
    ('shader_name', ostr, None),
    ('prop', ostr, None),
    ('value', ostr, None),
    ('keyword', ostr, None),
    ('enabled', ostr, None),
    ('node_type', ostr, None),
    ('node_id', ostr, None),
    ('node_action', ostr, None),
    ('output_node', ostr, None),
    ('output_slot', oint, None),
    ('input_node', ostr, None),
    ('input_slot', oint, None),
    ('edge_action', ostr, None),
    ('name', ostr, None),
    ('type', ostr, None),
    ('default_value', ostr, None),
    ('reference_name', ostr, None),
    ('new_name', ostr, None),
    ('layout', ostr, None),
    ('h_gap', ofloat, None),
    ('v_gap', ofloat, None),
))
tools.actions('shader', (
    ('get', "inspect path — shader name, properties, keywords"),
    ('create', "new shader; preset=unlit|lit|transparent or code=HLSL string"),
    ('set', "change prop+value or keyword+enabled on existing shader"),
    ('graph_get', "read Shader Graph nodes/edges"),
    ('graph_create', "new .shadergraph"),
    ('graph_node', "add/remove/configure a node; node_type, node_id, node_action"),
    ('graph_edge', "connect/disconnect slots; output_node/output_slot, input_node/input_slot, edge_action"),
    ('graph_add_property', ""),
    ('graph_remove_property', ""),
    ('graph_rename_property', ""),
    ('graph_get_layout', "read node positions as compact text"),
    ('graph_set_layout', "apply positions from layout text; layout=[id] x,y WxH lines"),
    ('graph_auto_layout', "auto-arrange nodes by data-flow; h_gap, v_gap optional"),
))


@tools.provide
async def shader(
    action: str,
    path: str,
    target: ostr = None,
    preset: ostr = None,
    code: ostr = None,
    shader_name: ostr = None,
    prop: ostr = None,
    value: ostr = None,
    keyword: ostr = None,
    enabled: ostr = None,
    node_type: ostr = None,
    node_id: ostr = None,
    node_action: ostr = None,
    output_node: ostr = None,
    output_slot: oint = None,
    input_node: ostr = None,
    input_slot: oint = None,
    edge_action: ostr = None,
    name: ostr = None,
    type: ostr = None,
    default_value: ostr = None,
    reference_name: ostr = None,
    new_name: ostr = None,
    layout: ostr = None,
    h_gap: ofloat = None,
    v_gap: ofloat = None,
) -> str:
    ("Read or write shader assets (.shader / .shadergraph). Creates or modifies shader assets. No confirmation required. Use when you need to inspect shader properties, create a new shader from a preset or raw HLSL, change a shader property/keyword, or build/edit a Shader Graph node network."
     "\n    For material shader assignment use `material` tool instead."
    )
    return await _send('shader', _args(
        action=rt.w_str(action),
        path=rt.w_str(path),
        target=rt.w_ostr(target),
        preset=rt.w_ostr(preset),
        code=rt.w_ostr(code),
        shader_name=rt.w_ostr(shader_name),
        prop=rt.w_ostr(prop),
        value=rt.w_ostr(value),
        keyword=rt.w_ostr(keyword),
        enabled=rt.w_ostr(enabled),
        node_type=rt.w_ostr(node_type),
        node_id=rt.w_ostr(node_id),
        node_action=rt.w_ostr(node_action),
        output_node=rt.w_ostr(output_node),
        output_slot=rt.w_oint(output_slot, raw=True),
        input_node=rt.w_ostr(input_node),
        input_slot=rt.w_oint(input_slot, raw=True),
        edge_action=rt.w_ostr(edge_action),
        name=rt.w_ostr(name),
        type=rt.w_ostr(type),
        default_value=rt.w_ostr(default_value),
        reference_name=rt.w_ostr(reference_name),
        new_name=rt.w_ostr(new_name),
        layout=rt.w_ostr(layout),
        h_gap=rt.w_ofloat(h_gap, raw=True),
        v_gap=rt.w_ofloat(v_gap, raw=True),
    ))


tools.expect('smart_build', 'RW', "Build scene objects from natural language description using MCP sampling + execute_code.", (
    ('description', str),
    ('ctx', Any),
))
tools.expect('snapshot', 'RO', "Capture or compare object state.", (
    ('path', str),
    ('label', str, "default"),
    ('compare', str, ""),
))
tools.expect('spatial_query', 'RO', "Spatial queries.", (
    ('action', str),
    ('path', ostr, None),
    ('target', ostr, None),
    ('distance', ofloat, None),
    ('radius', ofloat, None),
    ('component', ostr, None),
    ('cell_size', ofloat, None),
    ('layer_mask', ostr, None),
    ('center', ostr, None),
    ('vertices', ostr, None),
    ('region_id', ostr, None),
    ('cap', oint, None),
))
tools.actions('spatial_query', (
    ('nearest', "find closest object (optionally filtered by component name)"),
    ('in_front_of', "position in front of object at distance"),
    ('objects_in_radius', "list all objects within radius; path is optional when center='x,y,z' is given"),
    ('bounds_info', "detailed bounds/dimensions of object"),
    ('raycast', "cast ray from path/pos to target, returns hits sorted by distance"),
    ('spatial_map', "ASCII grid map of objects in XZ plane; cell_size in meters"),
    ('objects_in_polygon', "objects whose XZ pivot is inside a polygon; vertices='x1,z1;x2,z2;...' (>=3 pairs) or a previously defined region_id (always validated); cap=max results (default 50)"),
))
tools.expect_body('spatial_query', 'spatial')


@tools.provide
async def spatial_query(
    action: str,
    path: ostr = None,
    target: ostr = None,
    distance: ofloat = None,
    radius: ofloat = None,
    component: ostr = None,
    cell_size: ofloat = None,
    layer_mask: ostr = None,
    center: ostr = None,
    vertices: ostr = None,
    region_id: ostr = None,
    cap: oint = None,
) -> str:
    ("Spatial queries."
    )
    from .. import spatial as _biome_body_mod
    return await _biome_body_mod._spatial_query_body(
        action=action,
        path=path,
        target=target,
        distance=distance,
        radius=radius,
        component=component,
        cell_size=cell_size,
        layer_mask=layer_mask,
        center=center,
        vertices=vertices,
        region_id=region_id,
        cap=cap,
    )


tools.expect('sync_playtest_aliases_from_defs', 'RW', "Overwrite PlaytestConfig.asset aliases from a .defs text file.", (
    ('defs', str, "Assets/PlaytestDefs/farm_core.defs"),
    ('asset', str, "Assets/Configs/PlaytestConfig.asset"),
))


@tools.provide
async def sync_playtest_aliases_from_defs(
    defs: str = "Assets/PlaytestDefs/farm_core.defs",
    asset: str = "Assets/Configs/PlaytestConfig.asset",
) -> str:
    ("Overwrite PlaytestConfig.asset aliases from a .defs text file."
     "\n    defs: project-relative path to .defs file (default: Assets/PlaytestDefs/farm_core.defs)."
     "\n    asset: asset path to PlaytestConfig (default: Assets/Configs/PlaytestConfig.asset)."
     "\n    Invalidates AliasExpander cache after sync. Not allowed in Play Mode."
    )
    return await _send('sync_playtest_aliases_from_defs', _args(
        defs=rt.w_str(defs),
        asset=rt.w_str(asset),
    ))


tools.expect('sync_compilation', 'RW', "Refresh Unity and await its matching compile cycle within one timeout.", (
    ('resolve', bool, False),
    ('bump', bool, False),
    ('timeout', float, 120.0),
))
tools.expect('test_step', 'RW', "[Play Mode] Move character, snapshot state before/after, check console.", (
    ('path', str),
    ('position', str),
    ('checks_before', str, ""),
    ('checks_after', str, ""),
    ('wait_after', float, 0.5),
    ('timeout', float, 15.0),
))
tools.expect_body('test_step', 'runtime')


@tools.provide
async def test_step(
    path: str,
    position: str,
    checks_before: str = "",
    checks_after: str = "",
    wait_after: float = 0.5,
    timeout: float = 15.0,
) -> str:
    ("[Play Mode] Move character, snapshot state before/after, check console."
     "\n    checks_before/after: comma-separated 'path|component|field' triplets."
     "\n    Returns structured BEFORE/MOVE/AFTER/CONSOLE report."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._test_step_body(
        path=path,
        position=position,
        checks_before=checks_before,
        checks_after=checks_after,
        wait_after=wait_after,
        timeout=timeout,
    )


tools.expect('timeline', 'RW', "Unity Timeline (PlayableDirector / TimelineAsset). Use for multi-track cinematic sequences mixing animation, audio, activation, and custom tracks — not for per-object keyframes (use `animation` for that).", (
    ('path', str),
    ('action', str),
    ('track', ostr, None),
    ('track_type', ostr, None),
    ('clip', ostr, None),
    ('binding', ostr, None),
    ('start', ofloat, None),
    ('duration', ofloat, None),
    ('blend_in', ofloat, None),
    ('blend_out', ofloat, None),
    ('asset_path', ostr, None),
    ('director_path', ostr, None),
    ('tracks', ostr, None),
    ('time', ofloat, None),
    ('name', ostr, None),
    ('clip_in', ofloat, None),
    ('index', oint, None),
    ('offset', ofloat, None),
    ('value', ostr, None),
))
tools.actions('timeline', (
    ('get', ""),
    ('create', ""),
    ('edit', ""),
    ('add_track', "Animation|Audio|Activation|Signal|Control|Group"),
    ('remove_track', ""),
    ('add_clip', ""),
    ('remove_clip', ""),
    ('set_binding', ""),
    ('set_timing', ""),
    ('mute', ""),
    ('unmute', ""),
    ('lock', ""),
    ('unlock', ""),
    ('rename_track', ""),
    ('reorder_track', "index=target position"),
    ('duplicate_clip', "offset=time shift"),
    ('add_marker', ""),
    ('remove_marker', ""),
    ('set_track_offset', "value=offset mode (auto|transform|scene)"),
    ('set_duration', ""),
    ('add_sub_track', ""),
    ('set_clip_in', ""),
    ('get_bindings', ""),
    ('preview', ""),
))


@tools.provide
async def timeline(
    path: str,
    action: str,
    track: ostr = None,
    track_type: ostr = None,
    clip: ostr = None,
    binding: ostr = None,
    start: ofloat = None,
    duration: ofloat = None,
    blend_in: ofloat = None,
    blend_out: ofloat = None,
    asset_path: ostr = None,
    director_path: ostr = None,
    tracks: ostr = None,
    time: ofloat = None,
    name: ostr = None,
    clip_in: ofloat = None,
    index: oint = None,
    offset: ofloat = None,
    value: ostr = None,
) -> str:
    ("Unity Timeline (PlayableDirector / TimelineAsset). Use for multi-track cinematic sequences mixing animation, audio, activation, and custom tracks — not for per-object keyframes (use `animation` for that)."
     "\n    track=track name."
    )
    return await _send('timeline', _args(
        path=rt.w_str(path),
        action=rt.w_str(action),
        track=rt.w_ostr(track),
        track_type=rt.w_ostr(track_type),
        clip=rt.w_ostr(clip),
        binding=rt.w_ostr(binding),
        start=rt.w_ofloat(start, raw=True),
        duration=rt.w_ofloat(duration, raw=True),
        blend_in=rt.w_ofloat(blend_in, raw=True),
        blend_out=rt.w_ofloat(blend_out, raw=True),
        asset_path=rt.w_ostr(asset_path),
        director_path=rt.w_ostr(director_path),
        tracks=rt.w_ostr(tracks),
        time=rt.w_ofloat(time, raw=True),
        name=rt.w_ostr(name),
        clip_in=rt.w_ofloat(clip_in, raw=True),
        index=rt.w_oint(index, raw=True),
        offset=rt.w_ofloat(offset, raw=True),
        value=rt.w_ostr(value),
    ))


tools.expect('transfer_object', 'RW', "Move or copy a GameObject to another loaded scene.", (
    ('path', str),
    ('action', str),
    ('target_scene', ostr, None),
    ('parent', ostr, None),
    ('world_position_stays', bool, True),
))
tools.actions('transfer_object', (
    ('move', ""),
    ('copy', ""),
))


@tools.provide
async def transfer_object(
    path: str,
    action: str,
    target_scene: ostr = None,
    parent: ostr = None,
    world_position_stays: bool = True,
) -> str:
    ("Move or copy a GameObject to another loaded scene."
     "\n    target_scene: destination scene name. Omit = same scene (copy = duplicate)."
     "\n    parent: target parent path in destination scene."
     "\n    world_position_stays: preserve world transform (default True)."
    )
    return await _send('transfer_object', _args(
        path=rt.w_str(path),
        action=rt.w_str(action),
        target_scene=rt.w_ostr(target_scene),
        parent=rt.w_ostr(parent),
        world_position_stays=rt.w_bool(world_position_stays, True),
    ))


tools.expect('ui_intent', 'RW', "Convert NL intent to Unity UI hierarchy. Templates bypass Haiku.", (
    ('intent', str),
    ('parent', ostr, None),
    ('template', ostr, None),
    ('dry_run', bool, False),
))
tools.expect_body('ui_intent', 'ui_intent_tool')


@tools.provide
async def ui_intent(
    intent: str,
    parent: ostr = None,
    template: ostr = None,
    dry_run: bool = False,
) -> str:
    ("Convert NL intent to Unity UI hierarchy. Templates bypass Haiku."
     "\n    template: hud|menu|dialog|grid. dry_run=True skips execution."
    )
    from .. import ui_intent_tool as _biome_body_mod
    return await _biome_body_mod._ui_intent_body(
        intent=intent,
        parent=parent,
        template=template,
        dry_run=dry_run,
    )


tools.expect('uitk_element', 'RW', "Mutate or query a VisualElement in a UIDocument or PanelRenderer host", (
    ('action', Any),
    ('path', ostr, None),
    ('ref', ostr, None),
    ('selector', ostr, None),
    ('name', ostr, None),
    ('value', ostr, None),
    ('property', ostr, None),
    ('class_name', ostr, None),
))
tools.actions('uitk_element', (
    ('query', "find elements"),
    ('get', "read value/text"),
    ('set_style', ""),
    ('add_class', ""),
    ('remove_class', ""),
    ('get_style', ""),
    ('enable', ""),
    ('disable', ""),
))
tools.expect('uitk_file', 'RW', "Read or edit a UXML or USS asset file.", (
    ('path', str),
    ('action', Any, "read"),
    ('content', ostr, None),
    ('selector', ostr, None),
    ('attr', ostr, None),
    ('value', ostr, None),
    ('cls', ostr, None),
    ('parent', ostr, None),
    ('tag', ostr, None),
    ('attrs', ostr, None),
    ('prop', ostr, None),
))
tools.actions('uitk_file', (
    ('read', "return the file's UTF-8 text verbatim (no normalization)"),
    ('revert', "restore file to state before last write (single-level, cleared on domain reload)"),
    ('write', "full file replace; validates and triggers AssetDatabase.ImportAsset"),
    ('create_uxml', "new UXML file with minimal template; content optional"),
    ('create_uss', "new empty USS file; content optional"),
    ('set-attr', "set attribute on UXML element by name (selector=name, attr=attr, value=val)"),
    ('add-class', ""),
    ('remove-class', ""),
    ('add-element', "append child (parent=name, tag=ui:Label, attrs='k=v ...')"),
    ('remove-element', "delete UXML element and children by name"),
    ('set-rule', "set CSS property in USS rule; creates rule if selector absent"),
    ('remove-rule', "delete USS rule block by exact selector string"),
))
tools.expect('uitk_intent', 'RW', "Generate a UXML + USS file pair from a natural-language UI description.", (
    ('intent', str),
    ('name', str),
    ('path', str, "Assets/UI"),
    ('attach_to', ostr, None),
    ('template', ostr, None),
    ('dry_run', bool, False),
))
tools.expect_body('uitk_intent', 'uitk_intent_tool')


@tools.provide
async def uitk_intent(
    intent: str,
    name: str,
    path: str = "Assets/UI",
    attach_to: ostr = None,
    template: ostr = None,
    dry_run: bool = False,
) -> str:
    ("Generate a UXML + USS file pair from a natural-language UI description."
     "\n    Side effect: unless dry_run=True, writes both project assets; attach_to also adds a"
     "\n    UIDocument or PanelRenderer scene component. Completed steps are not rolled back if a later"
     "\n    step fails. Failure output distinguishes retained files, confirmed Unity"
     "\n    auto-reverts, and attempted files whose cleanup is uncertain. Without"
     "\n    template, invokes"
     "\n    configured Claude sampling and may"
     "\n    consume provider quota. For uGUI use ui_intent."
     "\n    template: hud|menu|dialog|settings|editor_window bypasses Haiku entirely."
     "\n    name: base filename (e.g. \"InventoryPanel\" → InventoryPanel.uxml + .uss)."
     "\n    path: output folder, default \"Assets/UI\"."
     "\n    attach_to: scene path to UIDocument or PanelRenderer GameObject to wire after creation."
     "\n    dry_run: return UXML+USS text without writing files."
    )
    from .. import uitk_intent_tool as _biome_body_mod
    return await _biome_body_mod._uitk_intent_body(
        intent=intent,
        name=name,
        path=path,
        attach_to=attach_to,
        template=template,
        dry_run=dry_run,
    )


tools.expect('undo', 'RW', "Undo the last N AI turns in the Unity Undo stack. Default: 1.", (
    ('turns', int, 1),
))


@tools.provide
async def undo(
    turns: int = 1,
) -> str:
    ("Undo the last N AI turns in the Unity Undo stack. Default: 1."
     "\n    warn: file-system operations (asset creation/deletion via asset tool) are"
     "\n    not reversed by undo. Only scene-object and component mutations are undoable."
    )
    return await _send('undo', _args(
        turns=rt.w_int(turns, raw=True),
    ))


tools.expect('unwire_event', 'DEL', "Remove persistent listener(s) from UnityEvent. Mutates scene. No confirmation required.", (
    ('path', str),
    ('component', str),
    ('event', str),
    ('index', oint, None),
))


@tools.provide
async def unwire_event(
    path: str,
    component: str,
    event: str,
    index: oint = None,
) -> str:
    ("Remove persistent listener(s) from UnityEvent. Mutates scene. No confirmation required."
     "\n    index: remove specific entry (0-based). Omit to clear all."
    )
    return await _send('unwire_event', _args(
        path=rt.w_str(path),
        component=rt.w_str(component),
        event=rt.w_str(event),
        index=rt.w_oint(index, raw=True),
    ))


tools.expect('use_skill', 'RW', "Execute a previously saved skill. params: comma-separated key=value for substitution.", (
    ('name', str),
    ('params', ostr, None),
))
tools.expect_body('use_skill', 'skills')


@tools.provide
async def use_skill(
    name: str,
    params: ostr = None,
) -> str:
    ("Execute a previously saved skill. params: comma-separated key=value for substitution."
    )
    from .. import skills as _biome_body_mod
    return await _biome_body_mod._use_skill_body(
        name=name,
        params=params,
    )


tools.expect('validate_playtest_aliases', 'RO', "Compare alias .defs text file vs PlaytestConfig.asset. Reports missing/extra/changed.", (
    ('defs', str, "Assets/PlaytestDefs/farm_core.defs"),
    ('asset', str, "Assets/Configs/PlaytestConfig.asset"),
))


@tools.provide
async def validate_playtest_aliases(
    defs: str = "Assets/PlaytestDefs/farm_core.defs",
    asset: str = "Assets/Configs/PlaytestConfig.asset",
) -> str:
    ("Compare alias .defs text file vs PlaytestConfig.asset. Reports missing/extra/changed."
     "\n    defs: project-relative path to .defs file (default: Assets/PlaytestDefs/farm_core.defs)."
     "\n    asset: asset path to PlaytestConfig (default: Assets/Configs/PlaytestConfig.asset)."
     "\n    Returns 'ok: N aliases in sync' when identical, or a diff report."
    )
    return await _send('validate_playtest_aliases', _args(
        defs=rt.w_str(defs),
        asset=rt.w_str(asset),
    ))


tools.expect('validate_references', 'RO', "Validate all ObjectReference fields under path recursively.", (
    ('path', str),
    ('depth', int, 3),
    ('verbose', bool, False),
    ('ignore_optional', bool, False),
))


@tools.provide
async def validate_references(
    path: str,
    depth: int = 3,
    verbose: bool = False,
    ignore_optional: bool = False,
) -> str:
    ("Validate all ObjectReference fields under path recursively."
     "\n    Returns JSON with integer missing_refs and errors. The total includes missing refs."
     "\n    The details field retains [ERROR]/[MISSING] lines and the human-readable summary."
     "\n    Use path=/ to scan the active scene."
     "\n    Use depth=1 for quick top-level scan, depth=3-5 for full subtree."
     "\n    verbose=True also shows [OK] lines (off by default to save tokens)."
     "\n    ignore_optional=True skips fields marked [Optional] (reduces noise)."
    )
    return await _send('validate_references', _args(
        path=rt.w_str(path),
        depth=rt.w_int(depth, raw=True),
        verbose=rt.w_bool(verbose, False),
        ignore_optional=rt.w_bool(ignore_optional, False),
    ))


tools.expect('validate_triggers', 'RO', "Check 3D trigger/collider overlaps. Warns if triggers closer than min_distance meters.", (
    ('root', str, "/"),
    ('min_distance', float, 3.0),
))


@tools.provide
async def validate_triggers(
    root: str = "/",
    min_distance: float = 3.0,
) -> str:
    ("Check 3D trigger/collider overlaps. Warns if triggers closer than min_distance meters."
    )
    return await _send('validate_triggers', _args(
        root=rt.w_str(root),
        min_distance=rt.w_float(min_distance),
    ))


tools.expect('verify_after_change', 'RW', "Single verification gate after code/scene changes.", (
    ('changed_files', str, ""),
    ('test_filter', str, ""),
    ('run_tests_mode', str, ""),
    ('playtests', str, ""),
    ('mark_id', str, ""),
    ('timeout', float, 300.0),
    ('auto_play', bool, False),
    ('restart_between', bool, False),
    ('suite_timeout', float, 300.0),
    ('report_format', str, "text"),
))
tools.expect_body('verify_after_change', 'verify')


@tools.provide
async def verify_after_change(
    changed_files: str = "",
    test_filter: str = "",
    run_tests_mode: str = "",
    playtests: str = "",
    mark_id: str = "",
    timeout: float = 300.0,
    auto_play: bool = False,
    restart_between: bool = False,
    suite_timeout: float = 300.0,
    report_format: str = "text",
) -> str:
    ("Single verification gate after code/scene changes."
     "\n    Gates are additive — only enabled ones run:"
     "\n    1. await_compile (always)"
     "\n    2. get_compile_errors (always)"
     "\n    3. validate_references on active scene roots (depth 3, always)"
     "\n    4. get_console_logs_since mark_id (if mark_id provided)"
     "\n    5. run_tests_wait mode filter (if run_tests_mode provided)"
     "\n    6. run_playtest_suite paths (if playtests provided)"
     "\n    Returns PASS only when ALL enabled gates pass."
     "\n    Failure includes which gate failed and recommended next command."
     "\n    Use report_format=json for compilation.state, references.missing_refs, references.errors, scope and the gate summary."
    )
    from .. import verify as _biome_body_mod
    return await _biome_body_mod._verify_after_change_body(
        changed_files=changed_files,
        test_filter=test_filter,
        run_tests_mode=run_tests_mode,
        playtests=playtests,
        mark_id=mark_id,
        timeout=timeout,
        auto_play=auto_play,
        restart_between=restart_between,
        suite_timeout=suite_timeout,
        report_format=report_format,
    )


tools.expect('vfx_intent', 'RW', "Convert NL intent to Unity VFX setup. Presets bypass Haiku entirely.", (
    ('target', str),
    ('intent', str),
    ('kind', str, "auto"),
    ('dry_run', bool, False),
))
tools.expect_body('vfx_intent', 'vfx_intent_tool')


@tools.provide
async def vfx_intent(
    target: str,
    intent: str,
    kind: str = "auto",
    dry_run: bool = False,
) -> str:
    ("Convert NL intent to Unity VFX setup. Presets bypass Haiku entirely."
     "\n    kind: particle|auto (shader/material not yet implemented). dry_run=True skips execution."
    )
    from .. import vfx_intent_tool as _biome_body_mod
    return await _biome_body_mod._vfx_intent_body(
        target=target,
        intent=intent,
        kind=kind,
        dry_run=dry_run,
    )


tools.expect('wait_until', 'RW_IDEM', "[Play Mode] Poll field until it matches value (or timeout).", (
    ('path', str),
    ('component', str),
    ('field', str),
    ('value', str),
    ('timeout', float, 5.0),
    ('negate', bool, False),
    ('abort_on_fail', bool, False),
))
tools.expect_body('wait_until', 'runtime')


@tools.provide
async def wait_until(
    path: str,
    component: str,
    field: str,
    value: str,
    timeout: float = 5.0,
    negate: bool = False,
    abort_on_fail: bool = False,
) -> str:
    ("[Play Mode] Poll field until it matches value (or timeout)."
     "\n    Python timeout = Unity timeout + 5s buffer."
     "\n    abort_on_fail=True: stops Play Mode on timeout."
    )
    from .. import runtime as _biome_body_mod
    return await _biome_body_mod._wait_until_body(
        path=path,
        component=component,
        field=field,
        value=value,
        timeout=timeout,
        negate=negate,
        abort_on_fail=abort_on_fail,
    )


tools.expect('watch', 'RW', "[Play Mode] Manage watches. Registers or removes watches. No confirmation required. action: add|remove|clear|reset.", (
    ('action', str),
    ('watch_id', str, ""),
    ('path', str, ""),
    ('component', str, ""),
    ('field', str, ""),
    ('condition', str, ""),
    ('trigger_action', str, "log"),
    ('interval_ms', int, 500),
))
tools.expect('wire_event', 'RW', "Wire UnityEvent persistent listener. Mutates scene. No confirmation required.", (
    ('path', str),
    ('component', str),
    ('event', str),
    ('target', str),
    ('method', str),
    ('arg_type', str, "void"),
    ('arg_value', ostr, None),
    ('target_component_type', ostr, None),
    ('parameter_types', ostr, None),
))


@tools.provide
async def wire_event(
    path: str,
    component: str,
    event: str,
    target: str,
    method: str,
    arg_type: str = "void",
    arg_value: ostr = None,
    target_component_type: ostr = None,
    parameter_types: ostr = None,
) -> str:
    ("Wire UnityEvent persistent listener. Mutates scene. No confirmation required."
     "\n    path: object with the event. component: type owning the event field."
     "\n    event: serialized field name (e.g. 'onClick', '_onComplete')."
     "\n    target: scene path or asset path. Auto-resolves component owning the method."
     "\n    method: method name (e.g. 'SetActive', 'Play')."
     "\n    arg_type: void|bool|int|float|string|object."
     "\n    arg_value: required when arg_type != void. For object: scene path or asset path."
     "\n    target_component_type: narrow component search to this type (e.g. 'Animator')."
     "\n    parameter_types: comma-separated param types to resolve overloads (e.g. 'string')."
    )
    return await _send('wire_event', _args(
        path=rt.w_str(path),
        component=rt.w_str(component),
        event=rt.w_str(event),
        target=rt.w_str(target),
        method=rt.w_str(method),
        arg_type=rt.w_str(arg_type),
        arg_value=rt.w_ostr(arg_value),
        target_component_type=rt.w_ostr(target_component_type),
        parameter_types=rt.w_ostr(parameter_types),
    ))


