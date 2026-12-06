package com.quietgomoku.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

class RoomFlowTest {

    private fun newRoom(): Room = Room("host-token", "invite-token")

    private fun Room.playBlackThenWhite(x1: Int, y1: Int, x2: Int, y2: Int): Long {
        var version = this.version
        move(Rules.BLACK, x1, y1, version)
        version = this.version
        move(Rules.WHITE, x2, y2, version)
        return this.version
    }

    @Test
    fun `加入对局分配白方并开始`() {
        val room = newRoom()
        assertEquals(Room.WAITING, room.status)
        val whiteToken = room.join("invite-token")
        assertEquals(Rules.BLACK, room.colorOf("host-token"))
        assertEquals(Rules.WHITE, room.colorOf(whiteToken))
        assertEquals(Room.PLAYING, room.status)
        assertTrue(room.version > 0)
    }

    @Test
    fun `错误邀请与重复加入被拒绝`() {
        val room = newRoom()
        try {
            room.join("bad")
            fail("应当拒绝错误邀请")
        } catch (e: RoomError) {
            assertEquals(403, e.status)
        }
        room.join("invite-token")
        try {
            room.join("invite-token")
            fail("应当拒绝第三名玩家")
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
    }

    @Test
    fun `非法落子被拒绝`() {
        val room = newRoom()
        room.join("invite-token")
        val v = room.version

        // 未轮到的白方
        try {
            room.move(Rules.WHITE, 0, 0, v)
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
        // 越界
        try {
            room.move(Rules.BLACK, 15, 0, v)
            fail()
        } catch (e: RoomError) {
            assertEquals(400, e.status)
        }
        // 过期版本
        try {
            room.move(Rules.BLACK, 0, 0, v - 1)
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
        // 合法落子
        room.move(Rules.BLACK, 0, 0, v)
        assertEquals(Rules.WHITE, room.turn)
        assertTrue(room.boardString().startsWith("1"))
        // 重复落子
        try {
            room.move(Rules.WHITE, 0, 0, room.version)
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
    }

    @Test
    fun `横向五连结束对局且禁止继续落子`() {
        val room = newRoom()
        room.join("invite-token")
        var v = room.version
        val blackMoves = listOf(0 to 0, 1 to 0, 2 to 0, 3 to 0, 4 to 0)
        val whiteMoves = listOf(0 to 1, 1 to 1, 2 to 1, 3 to 1)
        for (i in blackMoves.indices) {
            room.move(Rules.BLACK, blackMoves[i].first, blackMoves[i].second, room.version)
            if (i < whiteMoves.size) {
                room.move(Rules.WHITE, whiteMoves[i].first, whiteMoves[i].second, room.version)
            }
        }
        assertEquals(Room.FINISHED, room.status)
        assertEquals(Rules.BLACK, room.winner)
        assertEquals(5, room.winLine.size)
        try {
            room.move(Rules.WHITE, 10, 10, room.version)
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
    }

    @Test
    fun `和棋判定`() {
        val room = newRoom()
        val layout = IntArray(Rules.CELLS)
        var blackCount = 0
        var whiteCount = 0
        for (y in 0 until Rules.SIZE) {
            for (x in 0 until Rules.SIZE) {
                val parity = ((x / 2) + y) % 2
                layout[Rules.index(x, y)] = if (parity == 0) Rules.BLACK else Rules.WHITE
                if (parity == 0) blackCount++ else whiteCount++
            }
        }
        // 把 (14,14) 留空，由黑方落下最后一子
        layout[Rules.index(14, 14)] = Rules.EMPTY
        blackCount -= 1
        room.loadForTest(layout, Rules.BLACK, 224)
        room.move(Rules.BLACK, 14, 14, room.version)
        assertEquals(Room.FINISHED, room.status)
        assertEquals(Rules.EMPTY, room.winner)
        assertTrue(room.winLine.isEmpty())
        assertTrue(blackCount >= 0 && whiteCount >= 0)
    }

    @Test
    fun `悔棋需要对方同意并恢复落子方`() {
        val room = newRoom()
        room.join("invite-token")
        room.playBlackThenWhite(3, 3, 4, 4)

        room.undo(Rules.WHITE, "request")
        assertEquals(Rules.WHITE, room.undoRequestBy)
        // 申请期间禁止落子
        try {
            room.move(Rules.BLACK, 5, 5, room.version)
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
        // 申请者本人不能确认
        try {
            room.undo(Rules.WHITE, "accept")
            fail()
        } catch (e: RoomError) {
            assertEquals(409, e.status)
        }
        room.undo(Rules.BLACK, "accept")
        assertEquals(Rules.WHITE, room.turn)
        assertEquals(Rules.EMPTY, room.undoRequestBy)
        assertEquals(225, room.boardString().length)
        assertEquals('0', room.boardString()[Rules.index(4, 4)])
        // 恢复后可以继续落子（白方是当前落子方）
        room.move(Rules.WHITE, 4, 4, room.version)
        assertEquals(Rules.BLACK, room.turn)
    }

    @Test
    fun `拒绝悔棋后继续对局`() {
        val room = newRoom()
        room.join("invite-token")
        room.playBlackThenWhite(1, 1, 2, 2)
        room.undo(Rules.BLACK, "request")
        room.undo(Rules.WHITE, "reject")
        assertEquals(Rules.EMPTY, room.undoRequestBy)
        assertEquals(Rules.BLACK, room.turn)
        assertEquals('1', room.boardString()[Rules.index(1, 1)])
        room.move(Rules.BLACK, 3, 3, room.version)
        assertEquals(Rules.WHITE, room.turn)
    }

    @Test
    fun `认输判对方获胜`() {
        val room = newRoom()
        room.join("invite-token")
        room.resign(Rules.BLACK)
        assertEquals(Room.FINISHED, room.status)
        assertEquals(Rules.WHITE, room.winner)
    }

    @Test
    fun `再来一局交换黑白并清空棋盘`() {
        val room = newRoom()
        val whiteToken = room.join("invite-token")
        room.resign(Rules.WHITE)
        assertEquals(Rules.BLACK, room.winner)

        room.restart(Rules.BLACK, "request")
        room.restart(Rules.WHITE, "accept")

        assertEquals(Room.PLAYING, room.status)
        assertEquals(Rules.BLACK, room.turn)
        assertEquals(Rules.WHITE, room.colorOf("host-token"))
        assertEquals(Rules.BLACK, room.colorOf(whiteToken))
        assertEquals(Rules.EMPTY, room.winner)
        assertTrue(room.winLine.isEmpty())
        assertEquals(0, room.moveCount())
        assertEquals("0".repeat(Rules.CELLS), room.boardString())
    }

    @Test
    fun `只有主机可以结束对局`() {
        val room = newRoom()
        val whiteToken = room.join("invite-token")
        try {
            room.closeByHost(whiteToken)
            fail()
        } catch (e: RoomError) {
            assertEquals(403, e.status)
        }
        room.closeByHost("host-token")
        assertTrue(room.closed)
        try {
            Room("host2", "invite2").join("invite2")
            // 新房间不受影响
        } catch (e: RoomError) {
            fail("新房间不应受影响")
        }
    }

    @Test
    fun `版本号随状态变化递增`() {
        val room = newRoom()
        val start = room.version
        room.join("invite-token")
        assertNotEquals(start, room.version)
        val afterJoin = room.version
        room.resign(Rules.BLACK)
        assertTrue(room.version > afterJoin)
    }
}
