# Generated from dsl/tools.biome
# source-sha256=75c7b93d85eabd3e4a271d24824956aef2edb686212a94a61548368ae88b29ec
# Edit the source, then run biome generate.

PUBLIC_TO_WIRE: dict[str, str] = {
'execute_batch': 'batch',
'create_node': 'create_object',
'delete_node': 'delete_object',
'find_nodes': 'find_objects',
'list_components': 'get_components_list',
'get_console_logs': 'get_console',
'get_scene_tree': 'get_hierarchy',
'describe_node': 'get_object_detail',
'rename_node': 'rename_object',
'reparent_node': 'set_parent',
'set_component_property': 'set_property',
'undo': 'undo_last',
}
