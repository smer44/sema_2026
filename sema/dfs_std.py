from sema import Dfs
from sema.dfs import parents_default_fn, register_disjoint_parent_custom_fn


def collect_names(node, child_results):
    return {node.name}.union(*child_results)




collect_names_dfs =  Dfs(aggregate_fn=collect_names)



disjoing_edge_check = Dfs(
            children_fn=parents_default_fn,
            visit_fn=register_disjoint_parent_custom_fn,
            aggregate_fn=collect_names,
        )