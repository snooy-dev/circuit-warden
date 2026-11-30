import unittest
from unittest.mock import patch

from game.environment_caseframe import _patch, case_edges, joint_patches


class CaseFrameTests(unittest.TestCase):
    def test_touching_room_fragments_have_no_internal_frame(self):
        whole = ((0,0,400,300),)
        fragments = ((0,0,200,300),(200,0,400,300))
        self.assertEqual(set(case_edges(whole)), set(case_edges(fragments)))

    def test_structural_member_does_not_cover_open_passage(self):
        opening = ((80,0,160,200),)
        with patch('game.environment_caseframe._draw_face') as draw:
            _patch(None,(0,20,240,80),(0,0,1,1),opening,None,1,(255,255,255))
        self.assertEqual(draw.call_count,2)
        for call in draw.call_args_list:
            l,b,r,t,*_ = call.args[2][0]
            self.assertTrue(r <= 80 or l >= 160)

    def test_joint_shadow_stays_inside_metal_at_rim_step(self):
        openings = ((0,0,200,300),(200,0,500,100),(216,100,500,116))
        patches = joint_patches(openings)
        self.assertTrue(patches)
        for _,_,quads in patches:
            for quad in quads:
                x = sum(vertex[0] for vertex in quad)/4
                y = sum(vertex[1] for vertex in quad)/4
                self.assertFalse(any(l<x<r and b<y<t for l,b,r,t in openings))


if __name__ == '__main__':
    unittest.main()
