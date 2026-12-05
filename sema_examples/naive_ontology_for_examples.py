from sema import Ontology, ParentApplier
from sema.validator import Validator

o = Ontology()

root = o.clzd("Root")

action = o.clzd("Action",root, subject = ":Agentive", object=":Thing",action =True)
thing = o.clz("Thing",root, composition = ":byComposition", action = False)

byAgentiveness = o.clzd("byAgentiveness",thing,thingType="ByAgentiveness")
byComposition = o.clzd("byComposition",thing,thingType="ByComposition")

agentive = o.clz("Agentive",byAgentiveness, agentive = True)
passive = o.clz("Passive",byAgentiveness,agentive = False) # is non agentive


wooden = o.clz("Wooden",byComposition, material = "Wooden")

robot = o.clz("Robot",agentive)
furniture = o.clz("Furniture",passive)
table = o.clz("Table",furniture)



physicalInfluence = o.clz("PhysicalInfluence",action)
push = o.clz("Push",physicalInfluence)


robot_subject = o.inst("Robot1",robot)
table_object = o.inst("Table1",table, composition = wooden)


robot_push_action = o.inst("RobotPush",push,subject = robot_subject,object=table_object)


o.recalc_all_children()

va = Validator()

pa = ParentApplier()

pa.apply_deep(action)

pa.apply_deep(robot_push_action)

print(va.instance_deep(o,action,robot_push_action))