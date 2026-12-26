# Generated from dsl/tools.biome
# source-sha256=1715f106ce02c71711a777f6436dbb731687355ad8614c6d04faac1fbf01cfeb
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
