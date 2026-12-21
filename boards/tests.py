from django.test import TestCase
from django.urls import reverse

from .models import Board, Card


class BoardCrudTests(TestCase):
    def test_create_edit_delete_board(self):
        r = self.client.post(reverse('boards:create'), {'name': 'B1', 'description': ''})
        board = Board.objects.get()
        self.assertRedirects(r, board.get_absolute_url())
        self.client.post(reverse('boards:update', args=[board.pk]), {'name': 'B2', 'description': 'x'})
        board.refresh_from_db()
        self.assertEqual(board.name, 'B2')
        self.client.post(reverse('boards:delete', args=[board.pk]))
        self.assertEqual(Board.objects.count(), 0)

    def test_pages_render(self):
        board = Board.objects.create(name='B')
        Card.objects.create(board=board, title='C')
        for name, args in [('index', []), ('create', []), ('detail', [board.pk]), ('card_create', [board.pk])]:
            self.assertEqual(self.client.get(reverse(f'boards:{name}', args=args)).status_code, 200)


class CardCrudTests(TestCase):
    def setUp(self):
        self.board = Board.objects.create(name='B')

    def test_create_defaults_to_todo(self):
        self.client.post(reverse('boards:card_create', args=[self.board.pk]),
                         {'title': 'T', 'description': '', 'status': 'todo'})
        self.assertEqual(Card.objects.get().status, 'todo')

    def test_edit_and_delete(self):
        card = Card.objects.create(board=self.board, title='T')
        self.client.post(reverse('boards:card_update', args=[card.pk]),
                         {'title': 'T2', 'description': '', 'status': 'doing'})
        card.refresh_from_db()
        self.assertEqual((card.title, card.status), ('T2', 'doing'))
        self.client.post(reverse('boards:card_delete', args=[card.pk]))
        self.assertEqual(Card.objects.count(), 0)

    def test_move_status(self):
        card = Card.objects.create(board=self.board, title='T')
        for s in ('doing', 'done'):
            self.client.post(reverse('boards:card_move', args=[card.pk]), {'status': s})
            card.refresh_from_db()
            self.assertEqual(card.status, s)

    def test_move_rejects_invalid_and_get(self):
        card = Card.objects.create(board=self.board, title='T')
        self.client.post(reverse('boards:card_move', args=[card.pk]), {'status': 'bogus'})
        card.refresh_from_db()
        self.assertEqual(card.status, 'todo')
        self.assertEqual(self.client.get(reverse('boards:card_move', args=[card.pk])).status_code, 405)

    def test_cascade_delete(self):
        Card.objects.create(board=self.board, title='T')
        self.board.delete()
        self.assertEqual(Card.objects.count(), 0)