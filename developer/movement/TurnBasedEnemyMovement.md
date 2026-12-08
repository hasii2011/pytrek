# Turn-Based Enemy Movement Sequence Diagram

This diagram illustrates how `EnemyMovementMode.TurnBased` triggers a single tactical movement step for eligible surviving enemies after each player in-quadrant action (`pha`, `tor`, or `mov`).

```mermaid
sequenceDiagram
    actor Player
    participant CH as CommandHandler
    participant QM as QuadrantMediator
    participant EPM as EnterprisePhaserMediator
    participant ETM as EnterpriseTorpedoMediator
    participant EM as EnterpriseMediator
    participant BEM as BaseEnemyMediator
    participant INT as Intelligence
    participant Q as Quadrant

    alt Phasers (pha)
        Player->>CH: pha
        CH->>QM: firePhasers(quadrant)
        QM->>EPM: firePhasers(quadrant)
        EPM->>Q: removeDeadEnemies()
        QM->>QM: advanceTurnEnemyMovement(quadrant)
    else Photon Torpedoes (tor)
        Player->>CH: tor
        CH->>QM: fireEnterpriseTorpedoes(quadrant)
        QM->>ETM: fireEnterpriseTorpedoesAtKlingons(quadrant)
        loop Each frame while torpedoes in flight
            QM->>ETM: update(quadrant)
        end
        Note over ETM: Last torpedo hits/misses (len == 0)
        ETM->>QM: volleyCompleteCallback(quadrant)
    else Impulse Move (mov)
        Player->>CH: mov
        CH->>EM: doImpulseMove(quadrant, ...)
        loop Each frame while Enterprise glides
            EM->>EM: update(quadrant)
        end
        Note over EM: Enterprise arrives (inMotion == False)
        EM->>QM: advanceTurnEnemyMovement(quadrant)
    end

    Note over QM: Only executes when enemyMovementMode == TurnBased
    loop Each surviving enemy (Klingons, Commanders, SuperCommanders)
        QM->>BEM: executeMove(quadrant, enemy)
        BEM->>INT: canKlingonMoveInQuadrant(playerType, commanderPresent)
        INT-->>BEM: True / False
        opt Enemy eligible to move
            BEM->>Q: _findValidAdjacentMove(quadrant, oldPosition)
            opt Adjacent empty sector found
                BEM->>Q: _enemyMovedUpdateQuadrant(old -> EMPTY, new -> enemy SectorType)
                BEM->>BEM: _toArcadePoint(enemy, newPosition)
                BEM->>BEM: _playMoveSound()
            end
        end
    end
```
