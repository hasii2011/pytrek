# BaseEnemyMediator Movement Sequence Diagram

```mermaid
sequenceDiagram
    participant QM as QuadrantMediator
    participant BEM as BaseEnemyMediator
    participant INT as Intelligence
    participant Q as Quadrant
    participant E as BaseEnemy

    alt RealTime mode (every frame)
        QM->>BEM: moveEnemy(quadrant, enemy)
        BEM->>BEM: _canEnemyMove(quadrant, enemy)
        opt gameClock - timeSinceMovement > moveInterval
            BEM->>BEM: executeMove(quadrant, enemy)
        end
    else TurnBased mode (after pha / tor volley / mov arrival)
        QM->>BEM: executeMove(quadrant, enemy)
    end

    BEM->>BEM: _canEnemyMove(quadrant, enemy)
    opt isinstance(enemy, Klingon)
        BEM->>INT: canKlingonMoveInQuadrant(playerType, commanderPresent)
        INT-->>BEM: True / False
    end

    opt Enemy eligible to move
        BEM->>BEM: _findValidAdjacentMove(quadrant, oldPosition)
        loop Shuffled 8 Directions
            BEM->>Q: _checkEnemyMoveIsValid(quadrant, candidate)
            Q-->>BEM: True / False
        end
        BEM->>E: timeSinceMovement = gameClock
        opt newPosition != oldPosition
            BEM->>BEM: _enemyMovedUpdateQuadrant(quadrant, enemy, newPosition, oldPosition)
            BEM->>BEM: _determineEnemySectorType(enemy)
            BEM->>Q: oldSector = EMPTY, newSector = enemy SectorType
            BEM->>E: gameCoordinates = newPosition
            BEM->>BEM: _toArcadePoint(enemy, newPosition)
            BEM->>BEM: _playMoveSound()
        end
    end
```
