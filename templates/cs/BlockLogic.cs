using Sandbox.Common.ObjectBuilders;
using Sandbox.ModAPI;
using VRage.Game;
using VRage.Game.Components;
using VRage.ModAPI;
using VRage.ObjectBuilders;

namespace ModNamespace
{
    // Attached to every block matching the descriptor: the entity object builder for the block's <TypeId>
    // (MyObjectBuilder_<TypeId>, never a ...Definition one), always false, then the SubtypeIds (none = all of that
    // type). Unreliable on some types (custom turret controller, solar panel, oxygen farm); track those from a
    // session component instead. See kb/mod-scripting.md.
    [MyEntityComponentDescriptor(typeof(MyObjectBuilder_TerminalBlock), false, "PREFIX_LG_Example", "PREFIX_SG_Example")]
    public class ExampleBlockLogic : MyGameLogicComponent
    {
        IMyTerminalBlock block;

        public override void Init(MyObjectBuilder_EntityBase objectBuilder)
        {
            // May run off the main thread: only store references and ask for the first update.
            block = (IMyTerminalBlock)Entity;
            NeedsUpdate |= MyEntityUpdateEnum.BEFORE_NEXT_FRAME;
        }

        public override void UpdateOnceBeforeFrame()
        {
            if(block?.CubeGrid?.Physics == null)
                return; // projections and paste previews

            NeedsUpdate |= MyEntityUpdateEnum.EACH_100TH_FRAME;
        }

        public override void UpdateAfterSimulation100()
        {
            if(!block.IsWorking)
                return;

            // Every ~1.67 s while the game is not paused.
        }

        public override void MarkForClose()
        {
            // The block is being removed (destroyed, grinded, despawned). Unhook events here.
        }
    }
}
