import operator
from functools import reduce
from logging import NullHandler

AGGREGATE_NONE = 0
AGGREGATE_ENTER = 1
AGGREGATE_FINISH = 2


def entry_tuple_noagregate_fn(node, ctx):
    return (node, node.name, ctx,  AGGREGATE_NONE)

def id_by_name_fn(node):
    return node.name

def additional_init_disjoint_parents_fn(dfs):
    dfs.disjoint_parents = {}

def children_default_fn(node):
    return node.children

def parents_default_fn(node):
    return node.parents

def register_disjoint_parent_custom_fn(dfs, node, child):
    """Remember the child branch reaching a disjoint ancestor during upward DFS."""
    if child is None or not node.disjoint_children:
        return
    parent_id = dfs.node_to_id_fn(node)
    child_id = dfs.node_to_id_fn(child)
    dfs.disjoint_parents.setdefault(parent_id, child_id)


def continue_other_child_for_disjoint_parent_fn(dfs,entry):
    """Reject upward traversal reaching an ancestor through a different branch."""
    parent, parent_id, child, aggregate = entry

    if child is None or not parent.disjoint_children:
        return True

    registered_child_id = dfs.disjoint_parents.get(parent_id)
    return registered_child_id is None or dfs.node_to_id_fn(child) == registered_child_id

def visit_log_append_fn(dfs,node,parent_ctx):
    dfs.log.append(node)





class Dfs:



    def __init__(self,
        #entry_fn = entry_tuple_noagregate_fn,
        node_to_id_fn = id_by_name_fn,
        children_fn = children_default_fn,
        visit_fn=None,
        # None disables result aggregation.
        aggregate_fn = None,

        additional_init_fn = additional_init_disjoint_parents_fn,

        continue_fn = continue_other_child_for_disjoint_parent_fn
    ):
        #self.entry_fn = entry_fn
        self.node_to_id_fn = node_to_id_fn
        self.children_fn = children_fn
        self.visit_fn = visit_fn

        # None disables result aggregation.
        self.aggregate_fn = aggregate_fn

        self.additional_init_fn = additional_init_fn

        self.continue_fn = continue_fn






    def op_aggregate_fn(self, node, children_result):
        match node:
            case '+':
                return reduce(operator.add, children_result, 0)
            case '*':
                return reduce(operator.mul, children_result, 1)
            case '-':
                return children_result[0] - children_result[1]
            case '/':
                return children_result[0] / children_result[1]
            case _:
                return node, *children_result


    def get_visited_children_results_fn(self, visited, children):
        return [visited[self.node_to_id_fn(child)][2] for child in children]


    def parent_child_ctx_fn(self, parent, child):
        return parent




    def dfs(self,root, ctx=None):
        """Return True on completion, or False when continue_fn rejects an entry.
        Processing and aggregation results stay in visited.

        Aggregation requires  aggregate_fn to be not null
        accepting (node, children_results). Non-aggregating entries store None.
        """
        do_aggregate = AGGREGATE_ENTER if self.aggregate_fn else AGGREGATE_NONE
        do_visit = self.visit_fn != None

        root_entry = (root, self.node_to_id_fn(root), ctx,  do_aggregate)
        stack = [root_entry]
        self.last_root_id = root_entry[1]
        self.log = []
        #visited is a dict of fully visited and processed nodes with aggregated children if aggregation is done
        self.visited = dict()

        self.additional_init_fn(self)

        while stack:
            entry = stack.pop()
            node, node_id, ctx, aggregate = entry

            # Check every edge, including edges to already visited ancestors,
            # so another child of a disjoint ancestor cannot bypass validation.
            if not self.continue_fn(self, entry):
                return False

            # skip if fully visited
            if node_id in self.visited:
                if aggregate == AGGREGATE_FINISH:
                    children = self.children_fn(node)
                    children_result = self.get_visited_children_results_fn(self.visited, children)
                    result = self.aggregate_fn(node, children_result)
                    self.visited[node_id] = (node, ctx, result)
                continue




            visit_result = self.visit_fn(self, node, ctx) if do_visit else None





            children =  self.children_fn(node)

            # if we enter for aggregation, place current node again before its children, so that from stack will be pulled children and then this node again
            if aggregate == AGGREGATE_ENTER:
                entry_aggregate_finish = (node, node_id, ctx, AGGREGATE_FINISH)
                stack.append(entry_aggregate_finish)
            self.visited[node_id] = (node, ctx, visit_result)

            #we process children in any case
            for child in children:
                child_ctx = self.parent_child_ctx_fn(node, child)
                child_entry = (child, self.node_to_id_fn(child), child_ctx,  do_aggregate)
                stack.append(child_entry)
        return True



    def last_result(self):
        return self.visited[self.last_root_id][2]




