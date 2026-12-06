from sema import Ontology, ParentApplier
from sema.validator import Validator

o = Ontology()

root = o.clzd("Root")

action = o.clzd("Action",root, subject = ":Agentive", object=":Thing",action =True)
thing = o.clz("Thing",root, action = False)

material = o.clz("Material",thing , thingType="Material")
discrete_object = o.clz("Diskrete",thing ,composition = ":Material" , thingType="Diskrete")


agentive = o.clz("Agentive",discrete_object, agentive = True)
passive = o.clz("Passive",discrete_object,agentive = False) # is non agentive


wooden = o.clz("Wooden",material, material = "Wooden")

robot = o.clz("Robot",agentive)
furniture = o.clz("Furniture",passive)
table = o.clz("Table",furniture)



physicalInfluence = o.clz("PhysicalInfluence",action)
push = o.clz("Push",physicalInfluence)


robot_subject = o.inst("Robot1",robot)
table_object = o.inst("Table1",table, composition = wooden)


robot_push_action = o.inst("RobotPush",push,subject = robot_subject,object=table_object)

o.resolve_references_all()
o.recalc_all_children()

va = Validator()

pa = ParentApplier()

pa.apply_deep(o,action)

pa.apply_deep(o,robot_push_action)

print(va.instance_deep(o,action,robot_push_action))