from django.test import TestCase, Client
from django.contrib.auth.models import User
from listings.models import Listing
from messaging.models import Message

class MessagingAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.u1 = User.objects.create_user('alice', password='pass')
        self.u2 = User.objects.create_user('bob', password='pass')

        # Ensure userprofile objects exist (signals in users.models create them)
        try:
            self.u1.userprofile.avatar_url = '/static/img/alice.png'
            self.u1.userprofile.save()
        except Exception:
            pass

        try:
            self.u2.userprofile.avatar_url = ''
            self.u2.userprofile.save()
        except Exception:
            pass

        # create a listing
        self.listing = Listing.objects.create(title='Test', price=1.0, seller=self.u2)

        # messages between users (no listing attached)
        Message.objects.create(sending_user=self.u1, receiving_user=self.u2, body='hi from alice')
        Message.objects.create(sending_user=self.u2, receiving_user=self.u1, body='reply from bob')

    def test_conversations_list_includes_avatar_key(self):
        self.client.login(username='alice', password='pass')
        res = self.client.get('/messaging/api/conversations/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)
        bob_entry = next((c for c in data if c.get('username') == 'bob'), None)
        self.assertIsNotNone(bob_entry, msg="Conversation for 'bob' not found")
        self.assertIn('avatar', bob_entry)

    def test_conversation_detail_includes_sending_avatar_and_listing_id(self):
        self.client.login(username='alice', password='pass')
        res = self.client.get('/messaging/api/conversations/bob/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        msgs = res.json()
        self.assertIsInstance(msgs, list)
        self.assertTrue(all('sending_user_avatar' in m and 'listing_id' in m for m in msgs), msg="Missing keys in conversation detail")

    def test_send_message_ajax_returns_avatar_and_listing_id(self):
        self.client.login(username='alice', password='pass')
        res = self.client.post('/messaging/send/bob/', {'body': 'hello via api'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn('sending_user_avatar', data)
        self.assertIn('listing_id', data)

    def test_send_message_with_listing_saves_listing(self):
        self.client.login(username='alice', password='pass')
        res = self.client.post(f'/messaging/send/{self.u2.username}/', {'body': 'about your listing', 'listing_id': str(self.listing.pk)}, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(int(data.get('listing_id', 0)), self.listing.pk)
        # confirm DB record
        msg = Message.objects.get(pk=data['id'])
        self.assertIsNotNone(msg.listing)
        self.assertEqual(msg.listing.pk, self.listing.pk)
