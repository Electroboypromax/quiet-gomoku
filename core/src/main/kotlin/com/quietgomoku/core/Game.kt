package com.quietgomoku.core

/** 五子棋规则常量与胜负判定（纯 Kotlin，无 Android 依赖）。 */
object Rules {
    const val SIZE = 15
    const val CELLS = SIZE * SIZE
    const val EMPTY = 0
    const val BLACK = 1
    const val WHITE = 2

    fun index(x: Int, y: Int): Int = y * SIZE + x
    fun inBoard(x: Int, y: Int): Boolean = x in 0 until SIZE && y in 0 until SIZE
    fun opposite(color: Int): Int = if (color == BLACK) WHITE else BLACK

    /**
     * 以 (x, y) 为最后一手，检查是否形成五连或以上。
     * 返回获胜的棋子索引（按索引升序）；未获胜返回空列表。
     */
    fun winnerLine(board: IntArray, x: Int, y: Int, color: Int): List<Int> {
        val dirs = intArrayOf(1, 0, 0, 1, 1, 1, 1, -1)
        for (d in 0 until 4) {
            val dx = dirs[d * 2]
            val dy = dirs[d * 2 + 1]
            val cells = ArrayList<Int>(9)
            cells.add(index(x, y))
            var nx = x + dx
            var ny = y + dy
            while (inBoard(nx, ny) && board[index(nx, ny)] == color) {
                cells.add(index(nx, ny)); nx += dx; ny += dy
            }
            nx = x - dx
            ny = y - dy
            while (inBoard(nx, ny) && board[index(nx, ny)] == color) {
                cells.add(index(nx, ny)); nx -= dx; ny -= dy
            }
            if (cells.size >= 5) {
                cells.sort()
                return cells
            }
        }
        return emptyList()
    }
}

/** 对局操作被拒绝时抛出，status 直接映射为 HTTP 状态码。 */
class RoomError(val status: Int, override val message: String) : Exception(message)

/**
 * 主机权威的对局状态。所有会改变状态的方法都在实例锁内执行，
 * 状态版本号用于拒绝过期/重复的落子请求。
 */
class Room(internal val hostIdentity: String, val inviteToken: String) {

    companion object {
        const val WAITING = "waiting"
        const val PLAYING = "playing"
        const val FINISHED = "finished"
        private const val ONLINE_WINDOW_MS = 4000L
    }

    private class Move(val x: Int, val y: Int, val color: Int)

    var blackToken: String? = hostIdentity
        private set
    var whiteToken: String? = null
        private set

    val board = IntArray(Rules.CELLS)
    private val moves = ArrayList<Move>()
    private val lastSeen = LongArray(3)

    var version = 0L
        private set
    var status = WAITING
        private set
    var turn = Rules.BLACK
        private set
    var winner = Rules.EMPTY
        private set
    var winLine: List<Int> = emptyList()
        private set
    var lastMove = -1
        private set
    var undoRequestBy = Rules.EMPTY
        private set
    var restartRequestBy = Rules.EMPTY
        private set
    var closed = false
        private set

    fun moveCount(): Int = moves.size

    /** 225 个字符的棋盘串，字符 '0'/'1'/'2' 分别表示空/黑/白，索引为 y*15+x。 */
    @Synchronized
    fun boardString(): String {
        val chars = CharArray(Rules.CELLS)
        for (i in board.indices) chars[i] = '0' + board[i]
        return String(chars)
    }

    /** 由令牌解析玩家颜色；同时刷新该玩家的在线时间。0 表示无效。 */
    @Synchronized
    fun colorOf(token: String?): Int {
        if (token.isNullOrEmpty()) return Rules.EMPTY
        val color = when (token) {
            blackToken -> Rules.BLACK
            whiteToken -> Rules.WHITE
            else -> Rules.EMPTY
        }
        if (color != Rules.EMPTY) lastSeen[color] = System.currentTimeMillis()
        return color
    }

    fun isHost(color: Int): Boolean = color != Rules.EMPTY && tokenOf(color) == hostIdentity

    fun isHostToken(token: String?): Boolean = token != null && token == hostIdentity

    private fun tokenOf(color: Int): String? = if (color == Rules.BLACK) blackToken else whiteToken

    fun opponentOnline(color: Int): Boolean {
        val other = Rules.opposite(color)
        if (tokenOf(other) == null) return false
        return System.currentTimeMillis() - lastSeen[other] < ONLINE_WINDOW_MS
    }

    @Synchronized
    fun join(invite: String?): String {
        if (closed) throw RoomError(410, "对局已结束")
        if (invite == null || invite != inviteToken) throw RoomError(403, "邀请链接无效")
        if (whiteToken != null) throw RoomError(409, "对局已满")
        if (status != WAITING) throw RoomError(409, "对局已开始")
        val token = Tokens.newToken()
        whiteToken = token
        status = PLAYING
        version += 1
        lastSeen[Rules.WHITE] = System.currentTimeMillis()
        return token
    }

    @Synchronized
    fun move(color: Int, x: Int, y: Int, expectedVersion: Long) {
        requirePlayer(color)
        if (status != PLAYING) throw RoomError(409, "对局尚未开始或已结束")
        if (undoRequestBy != Rules.EMPTY) throw RoomError(409, "悔棋处理中，暂时不能落子")
        if (!Rules.inBoard(x, y)) throw RoomError(400, "坐标越界")
        if (turn != color) throw RoomError(409, "还没轮到你落子")
        if (expectedVersion != version) throw RoomError(409, "棋局状态已更新")
        val idx = Rules.index(x, y)
        if (board[idx] != Rules.EMPTY) throw RoomError(409, "该位置已有棋子")

        board[idx] = color
        moves.add(Move(x, y, color))
        lastMove = idx
        val line = Rules.winnerLine(board, x, y, color)
        if (line.isNotEmpty()) {
            status = FINISHED
            winner = color
            winLine = line
        } else if (moves.size == Rules.CELLS) {
            status = FINISHED
            winner = Rules.EMPTY
            winLine = emptyList()
        } else {
            turn = Rules.opposite(color)
        }
        version += 1
    }

    @Synchronized
    fun undo(color: Int, action: String) {
        requirePlayer(color)
        if (status != PLAYING) throw RoomError(409, "对局尚未开始或已结束")
        when (action) {
            "request" -> {
                if (moves.isEmpty()) throw RoomError(409, "没有可悔的棋")
                if (undoRequestBy != Rules.EMPTY) throw RoomError(409, "已有悔棋申请在处理")
                undoRequestBy = color
                version += 1
            }
            "accept", "reject" -> {
                if (undoRequestBy == Rules.EMPTY) throw RoomError(409, "没有待处理的悔棋申请")
                if (undoRequestBy == color) throw RoomError(409, "需要对方确认")
                if (action == "accept") {
                    val removed = moves.removeAt(moves.size - 1)
                    board[Rules.index(removed.x, removed.y)] = Rules.EMPTY
                    turn = removed.color
                    lastMove = if (moves.isEmpty()) -1 else Rules.index(moves.last().x, moves.last().y)
                }
                undoRequestBy = Rules.EMPTY
                version += 1
            }
            else -> throw RoomError(400, "未知操作")
        }
    }

    @Synchronized
    fun resign(color: Int) {
        requirePlayer(color)
        if (status != PLAYING) throw RoomError(409, "对局尚未开始或已结束")
        winner = Rules.opposite(color)
        status = FINISHED
        version += 1
    }

    @Synchronized
    fun restart(color: Int, action: String) {
        requirePlayer(color)
        if (status != FINISHED) throw RoomError(409, "对局尚未结束")
        when (action) {
            "request" -> {
                if (restartRequestBy != Rules.EMPTY) throw RoomError(409, "已有再来一局申请在处理")
                restartRequestBy = color
                version += 1
            }
            "accept", "reject" -> {
                if (restartRequestBy == Rules.EMPTY) throw RoomError(409, "没有待处理的申请")
                if (restartRequestBy == color) throw RoomError(409, "需要对方确认")
                if (action == "accept") {
                    val oldBlack = blackToken
                    blackToken = whiteToken
                    whiteToken = oldBlack
                    restartRequestBy = Rules.EMPTY
                    undoRequestBy = Rules.EMPTY
                    newGameLocked()
                } else {
                    restartRequestBy = Rules.EMPTY
                }
                version += 1
            }
            else -> throw RoomError(400, "未知操作")
        }
    }

    @Synchronized
    fun closeByHost(token: String?) {
        if (!isHostToken(token)) throw RoomError(403, "只有主机可以结束对局")
        if (closed) return
        closed = true
        version += 1
    }

    private fun newGameLocked() {
        board.fill(Rules.EMPTY)
        moves.clear()
        lastMove = -1
        winLine = emptyList()
        winner = Rules.EMPTY
        status = PLAYING
        turn = Rules.BLACK
    }

    private fun requirePlayer(color: Int) {
        if (color == Rules.EMPTY) throw RoomError(401, "身份无效")
    }

    /** 测试用：直接装载一个局面（不经过落子合法性检查）。 */
    internal fun loadForTest(boardLayout: IntArray, nextTurn: Int, movesCount: Int) {
        boardLayout.copyInto(board)
        turn = nextTurn
        status = PLAYING
        repeat(movesCount) { moves.add(Move(0, 0, Rules.BLACK)) }
    }
}
