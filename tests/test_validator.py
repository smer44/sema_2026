import unittest

from sema import Ontology
from sema.validator import Validator


class ValidatorInstanceTests(unittest.TestCase):
    def setUp(self):
        self.ontology = Ontology()
        person = self.ontology.clz("Person")
        employee = self.ontology.clz("Employee", person)
        place = self.ontology.clz("Place")
        home = self.ontology.clz("Home", place)
        self.alice = self.ontology.inst("Alice", employee)
        self.ontology.inst("ExpectedDwelling", place, category="dwelling")
        self.house = self.ontology.inst("House", home, category="dwelling")
        self.blueprint = self.ontology.clz(
            "Action", subject=person, object=":ExpectedDwelling"
        )
        self.instance = self.ontology.inst(
            "Visit", subject=self.alice, object=self.house
        )
        self.validator = Validator()

    def test_all_required_fields_accept_entity_and_reference_blueprints(self):
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            True,
        )

    def test_missing_required_field_is_rejected(self):
        del self.instance.fields["subject"]
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            False,
        )

    def test_none_required_field_is_rejected(self):
        self.instance.fields["subject"] = None
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            False,
        )

    def test_invalid_second_field_is_rejected(self):
        self.instance.fields["object"] = self.alice
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            False,
        )

    def test_none_blueprint_field_can_be_absent(self):
        self.blueprint.fields["optional"] = None
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            True,
        )

    def test_none_blueprint_field_does_not_validate_its_value(self):
        self.blueprint.fields["optional"] = None
        self.instance.fields["optional"] = object()
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            True,
        )

    def test_empty_blueprint_is_accepted(self):
        blueprint = self.ontology.clz("Empty")
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, blueprint, self.instance
            ),
            True,
        )

    def test_extra_instance_fields_are_ignored(self):
        self.instance.fields["extra"] = object()
        self.assertIs(
            self.validator.instance_deep(
                self.ontology, self.blueprint, self.instance
            ),
            True,
        )


if __name__ == "__main__":
    unittest.main()
