# Generated from dsl/tools.biome
# source-sha256=9b7d54ea571406853b2abb51f21d7271956bf66a8beeaba7c994aaab4b0d1f7c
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
