package com.quietgomoku.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class GameRulesTest {

    private fun empty(): IntArray = IntArray(Rules.CELLS)

    private fun put(board: IntArray, color: Int, cells: List<Pair<Int, Int>>) {
        for ((x, y) in cells) board[Rules.index(x, y)] = color
    }

    @Test
    fun `横向五连`() {
        val board = empty()
        put(board, Rules.BLACK, listOf(0 to 0, 1 to 0, 2 to 0, 3 to 0))
        board[Rules.index(4, 0)] = Rules.BLACK
        val line = Rules.winnerLine(board, 4, 0, Rules.BLACK)
        assertEquals(5, line.size)
    }

    @Test
    fun `纵向五连`() {
        val board = empty()
        put(board, Rules.WHITE, listOf(7 to 2, 7 to 3, 7 to 4, 7 to 5))
        board[Rules.index(7, 6)] = Rules.WHITE
        assertEquals(5, Rules.winnerLine(board, 7, 6, Rules.WHITE).size)
    }

    @Test
    fun `两个斜向五连`() {
        val down = empty()
        put(down, Rules.BLACK, listOf(1 to 1, 2 to 2, 3 to 3, 4 to 4))
        down[Rules.index(5, 5)] = Rules.BLACK
        assertEquals(5, Rules.winnerLine(down, 5, 5, Rules.BLACK).size)

        val up = empty()
        put(up, Rules.BLACK, listOf(1 to 5, 2 to 4, 3 to 3, 4 to 2))
        up[Rules.index(5, 1)] = Rules.BLACK
        assertEquals(5, Rules.winnerLine(up, 5, 1, Rules.BLACK).size)
    }

    @Test
    fun `六连及以上也算获胜`() {
        val board = empty()
        put(board, Rules.BLACK, listOf(2 to 8, 3 to 8, 4 to 8, 5 to 8, 6 to 8))
        board[Rules.index(7, 8)] = Rules.BLACK
        assertEquals(6, Rules.winnerLine(board, 7, 8, Rules.BLACK).size)
    }

    @Test
    fun `棋盘边缘获胜`() {
        val bottom = empty()
        put(bottom, Rules.WHITE, listOf(10 to 11, 11 to 11, 12 to 11, 13 to 11))
        bottom[Rules.index(14, 11)] = Rules.WHITE
        assertEquals(5, Rules.winnerLine(bottom, 14, 11, Rules.WHITE).size)

        val left = empty()
        put(left, Rules.BLACK, listOf(0 to 0, 0 to 1, 0 to 2, 0 to 3))
        left[Rules.index(0, 4)] = Rules.BLACK
        assertEquals(5, Rules.winnerLine(left, 0, 4, Rules.BLACK).size)
    }

    @Test
    fun `被对方棋子隔断不算获胜`() {
        val board = empty()
        put(board, Rules.BLACK, listOf(3 to 3, 4 to 3, 5 to 3, 7 to 3, 8 to 3))
        board[Rules.index(6, 3)] = Rules.WHITE
        assertTrue(Rules.winnerLine(board, 8, 3, Rules.BLACK).isEmpty())
    }

    @Test
    fun `四连不算获胜`() {
        val board = empty()
        put(board, Rules.BLACK, listOf(1 to 2, 2 to 2, 3 to 2, 4 to 2))
        assertTrue(Rules.winnerLine(board, 4, 2, Rules.BLACK).isEmpty())
    }
}
