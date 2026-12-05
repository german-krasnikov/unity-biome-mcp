# Generated from dsl/tools.biome
# source-sha256=75c7b93d85eabd3e4a271d24824956aef2edb686212a94a61548368ae88b29ec
# Edit the source, then run biome generate.

BLAST_RADIUS: dict[str, int] = {
    'execute_batch': 3,
    'create_node': 2,
    'delete_node': 4,
    'execute_code': 5,
    'find_nodes': 0,
    'get_component': 0,
    'get_scene_tree': 0,
    'describe_node': 0,
    'inspect': 0,
    'manage_component': 2,
    'query_state': 0,
    'scene': 3,
    'screenshot': 0,
    'set_active': 1,
    'set_material': 1,
    'set_component_property': 1,
    'wire_event': 2,
}
