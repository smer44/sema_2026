#Here is an example representing the text:
# An autonomous robot pushes a wooden table.
# The table has four legs.
# The table casts a shadow on the floor.

from dataclasses import replace

from sema import ParentApplier, ToStr_Pretty
from sema.validator import Validator
from sema_examples.naive_ontology_for_examples import (
    action,
    agentive,
    byComposition,
    o,
    robot_push_action,
    robot_subject,
    table_object,
    thing,
)


validator = Validator()

pa = ParentApplier()

pp = ToStr_Pretty()

thing_blueprint = replace(thing, fields=dict(thing.fields, composition=byComposition))
action_blueprint = replace(
    action, fields=dict(action.fields, subject=agentive, object=thing_blueprint)
)

pa.apply_deep(robot_push_action)
pa.apply_deep(robot_subject)
pa.apply_deep(table_object)


#print(pp(action_blueprint))
#print(pp(robot_push_action))


# Validate all required Action fields together.
#assert validator.instance_deep(o, action_blueprint, robot_push_action)



# Resolve the subject blueprint "Agentive" from the ontology.

print(f"validator.descendant_by_entity_name_deep of  {action.fields["subject"]} , {robot_push_action.fields["subject"]}")
result = validator.descendant_by_entity_name_deep(
    o, action.fields["subject"], robot_push_action.fields["subject"]
)
print(result)

# A blueprint can also be supplied as an entity reference.
assert validator.descendant_by_entity_name_deep(
    o, thing, robot_push_action.fields["object"]
)

# A table is not an Agentive descendant, so it cannot be the subject.
assert not validator.descendant_by_entity_name_deep(
    o, action.fields["subject"], robot_push_action.fields["object"]
)





