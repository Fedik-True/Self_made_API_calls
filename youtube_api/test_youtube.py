"""Tests without the internet and without an API key: python -m unittest"""
import csv
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import youtube_data
from visualize import METRICS, build_chart, load_videos, short_title, video_link
from youtube_data import YoutubeData


class Request:
    def __init__(self, response):
        self.response = response

    def execute(self):
        return self.response


class FakeYoutube:
    """Answers like the real API: pages of 50 items and only the fields the video really has."""

    def __init__(self, videos, channel_exists=True):
        self.all_videos = videos
        self.channel_exists = channel_exists
        self.batch_sizes = []
        self._resource = None

    def channels(self):
        self._resource = 'channels'
        return self

    def playlistItems(self):
        self._resource = 'playlistItems'
        return self

    def videos(self):
        self._resource = 'videos'
        return self

    def list(self, **params):
        if self._resource == 'channels':
            if not self.channel_exists:
                return Request({'pageInfo': {'totalResults': 0}})
            return Request({'items': [{'contentDetails': {'relatedPlaylists': {'uploads': 'UU1'}}}]})

        if self._resource == 'playlistItems':
            start = int(params.get('pageToken') or 0)
            page = self.all_videos[start:start + params['maxResults']]
            response = {'items': [
                {'contentDetails': {'videoId': v['id'], 'videoPublishedAt': v['date']}} for v in page
            ]}
            if start + params['maxResults'] < len(self.all_videos):
                response['nextPageToken'] = str(start + params['maxResults'])
            return Request(response)

        ids = params['id'].split(',')
        self.batch_sizes.append(len(ids))
        by_id = {v['id']: v for v in self.all_videos}
        return Request({'items': [
            {
                'id': video_id,
                'snippet': {'title': by_id[video_id]['title'], 'publishedAt': by_id[video_id]['date']},
                'statistics': by_id[video_id]['statistics'],
                'contentDetails': {'duration': 'PT10M'},
            }
            for video_id in ids
        ]})


def video(number, date='2026-05-01T10:00:00Z', **statistics):
    return {
        'id': f'id{number}',
        'title': f'Video {number}',
        'date': date,
        'statistics': statistics or {'viewCount': '1000', 'likeCount': '50', 'commentCount': '5'},
    }


class YoutubeDataTests(unittest.TestCase):
    def test_reads_all_pages_and_asks_in_batches_of_50(self):
        client = FakeYoutube([video(n) for n in range(120)])
        videos = YoutubeData('@Test', client=client).get_videos_resources()
        self.assertEqual(len(videos), 120)
        self.assertEqual(client.batch_sizes, [50, 50, 20])

    def test_skips_videos_before_start_date(self):
        client = FakeYoutube([video(1), video(2, date='2025-12-31T23:59:59Z')])
        videos = YoutubeData('@Test', client=client).get_videos_resources()
        self.assertEqual([v['video_id'] for v in videos], ['id1'])

    def test_disabled_comments_are_empty_not_zero(self):
        client = FakeYoutube([video(1, viewCount='1000', likeCount='50')])
        videos = YoutubeData('@Test', client=client).get_videos_resources()
        self.assertEqual(videos[0]['comments'], '')
        self.assertEqual(videos[0]['views'], 1000)

    def test_unknown_channel_has_a_readable_error(self):
        client = FakeYoutube([], channel_exists=False)
        with self.assertRaisesRegex(ValueError, '@Nobody'):
            YoutubeData('@Nobody', client=client).get_videos_resources()

    def test_csv_can_be_read_back(self):
        client = FakeYoutube([video(1)])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(youtube_data, 'DATA_DIR', Path(folder) / 'data'):
            path = YoutubeData('@Test', client=client).download_csv()
            with open(path, encoding='utf-8') as file:
                rows = list(csv.DictReader(file))
        self.assertEqual(rows[0]['title'], 'Video 1')


class ChartTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        path = Path(self.folder.name) / 'test.csv'
        path.write_text(
            'video_id,title,published_at,views,likes,comments,duration\n'
            'new,Same title,2026-03-01T10:00:00Z,1000,100,1,PT1M\n'
            'old,Same title,2026-01-01T10:00:00Z,4000,100,,PT1M\n',
            encoding='utf-8',
        )
        self.df = load_videos(path)

    def tearDown(self):
        self.folder.cleanup()

    def test_videos_are_sorted_from_the_oldest(self):
        self.assertEqual(self.df['video_id'].tolist(), ['old', 'new'])

    def test_likes_per_1000_views(self):
        self.assertEqual(self.df['likes_per_1000'].tolist(), [25.0, 100.0])

    def test_two_videos_with_the_same_title_stay_two_points(self):
        fig = build_chart(self.df, 'Test')
        self.assertEqual(list(fig.data[0].x), ['old', 'new'])

    def test_every_title_links_to_its_video(self):
        fig = build_chart(self.df, 'Test')
        self.assertIn('watch?v=old', fig.layout.xaxis.ticktext[0])
        self.assertIn('watch?v=new', fig.layout.xaxis.ticktext[1])

    def test_buttons_switch_every_metric(self):
        fig = build_chart(self.df, 'Test')
        buttons = fig.layout.updatemenus[0].buttons
        self.assertEqual([b.label for b in buttons], list(METRICS.values()))
        self.assertEqual(buttons[1].args[0]['y'], [[100, 100]])

    def test_titles_are_shortened_and_escaped(self):
        self.assertEqual(short_title('Krátky názov (SK Titulky)'), 'Krátky názov')
        self.assertEqual(len(short_title('x' * 80)), 34)
        self.assertIn('&lt;b&gt;', video_link('id', '<b>'))


if __name__ == '__main__':
    unittest.main()
