from django.test import TestCase
from django.urls import reverse

from .models import Label


class LabelTests(TestCase):
    def setUp(self):
        self.label = Label.objects.create(
            name="Urgent",
            description="Needs immediate attention",
            color="#EF4444",
            is_active=True,
        )

    def test_index_lists_labels(self):
        response = self.client.get(reverse("labels:index"))
        self.assertContains(response, "Urgent")

    def test_keyword_search_matches_name_or_description(self):
        response = self.client.get(reverse("labels:index"), {"q": "immediate"})
        self.assertContains(response, "Urgent")

    def test_status_filter(self):
        inactive = Label.objects.create(name="Later", is_active=False)
        response = self.client.get(
            reverse("labels:index"), {"status": "inactive"}
        )
        self.assertContains(response, inactive.name)
        self.assertNotContains(response, self.label.name)

    def test_create_edit_and_delete(self):
        create_response = self.client.post(
            reverse("labels:create"),
            {
                "name": "Review",
                "description": "Ready for review",
                "color": "#22C55E",
                "is_active": "on",
            },
        )
        self.assertRedirects(create_response, reverse("labels:index"))

        created = Label.objects.get(name="Review")
        edit_response = self.client.post(
            reverse("labels:edit", args=[created.pk]),
            {
                "name": "Reviewed",
                "description": "Review complete",
                "color": "#22C55E",
                "is_active": "on",
            },
        )
        self.assertRedirects(edit_response, reverse("labels:index"))
        created.refresh_from_db()
        self.assertEqual(created.name, "Reviewed")

        delete_response = self.client.post(
            reverse("labels:delete", args=[created.pk])
        )
        self.assertRedirects(delete_response, reverse("labels:index"))
        self.assertFalse(Label.objects.filter(pk=created.pk).exists())
