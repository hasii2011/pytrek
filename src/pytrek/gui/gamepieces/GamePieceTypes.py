
from typing import List
from typing import NewType
from typing import TypeAlias

from pytrek.gui.gamepieces.base.BaseEnemy import BaseEnemy

Enemy: TypeAlias = BaseEnemy
Enemies = NewType('Enemies', List[Enemy])


PhotonTorpedoId = NewType('PhotonTorpedoId', str)
EnemyTorpedoId  = NewType('EnemyTorpedoId', str)
EnemyFollowerId = NewType('EnemyFollowerId', str)
