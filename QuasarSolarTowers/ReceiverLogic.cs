using System;
using System.Text;
using Sandbox.Common.ObjectBuilders;
using Sandbox.ModAPI;
using VRage.Game;
using VRage.Game.Components;
using VRage.Game.ModAPI;
using VRage.Game.ModAPI.Network;
using VRage.ModAPI;
using VRage.ObjectBuilders;
using VRage.Sync;
using VRageMath;

namespace QuasarSolarTowers
{
    // Takes the heat heliostats send it, up to Config.ReceiverIntakeCapMW, into the heat pool of its grid
    // (TowerSession). Clients see the results through the synced fields.
    [MyEntityComponentDescriptor(typeof(MyObjectBuilder_TerminalBlock), false, "QST_LG_SolarReceiver")]
    public class ReceiverLogic : MyGameLogicComponent
    {
        public IMyTerminalBlock Block;

        // Server state, written by TowerSession each pool update
        public float IncomingMW;
        public float IntakeMW;
        public int AimedCount;

        MySync<float, SyncDirection.FromServer> syncIncoming = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncIntake = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<int, SyncDirection.FromServer> syncAimed = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<bool, SyncDirection.FromServer> syncHasBase = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block

        public Vector3D AimPoint { get { return Block.WorldAABB.Center; } }

        public bool CanReceive
        {
            get { return Block.IsWorking && Block.CubeGrid.IsStatic && Block.CubeGrid.Physics != null; }
        }

        public override void Init(MyObjectBuilder_EntityBase objectBuilder)
        {
            Block = (IMyTerminalBlock)Entity;
            NeedsUpdate |= MyEntityUpdateEnum.BEFORE_NEXT_FRAME;
        }

        public override void UpdateOnceBeforeFrame()
        {
            if(Block.CubeGrid?.Physics == null || TowerSession.Instance == null)
                return;

            TowerSession.Instance.Register(this);
            Block.AppendingCustomInfo += AppendInfo;
            if(syncIntake != null)
            {
                syncIntake.ValueChanged += s => Refresh();
                syncIncoming.ValueChanged += s => Refresh();
                syncAimed.ValueChanged += s => Refresh();
                syncHasBase.ValueChanged += s => Refresh();
            }
        }

        public override void Close()
        {
            TowerSession.Instance?.Unregister(this);
            if(Block != null)
                Block.AppendingCustomInfo -= AppendInfo;
        }

        // May the heliostat at p send heat here: working, on a station, in range, same owner or faction.
        public bool IsValidFor(HeliostatLogic h, Vector3D p)
        {
            if(Block.Closed || !CanReceive)
                return false;
            if(Vector3D.DistanceSquared(p, AimPoint) > Config.MaxRange * Config.MaxRange)
                return false;
            if(h.Block.OwnerId == Block.OwnerId)
                return true;
            var rel = h.Block.GetUserRelationToOwner(Block.OwnerId);
            return rel == MyRelationsBetweenPlayerAndBlock.Owner || rel == MyRelationsBetweenPlayerAndBlock.FactionShare;
        }

        // Server, every Config.DisplayPeriod ticks.
        public void UpdateDisplay(bool hasBase)
        {
            if(syncIntake == null)
                return;
            if(System.Math.Abs(syncIncoming.Value - IncomingMW) > 0.01f)
                syncIncoming.Value = IncomingMW;
            if(System.Math.Abs(syncIntake.Value - IntakeMW) > 0.01f)
                syncIntake.Value = IntakeMW;
            syncAimed.Value = AimedCount;
            syncHasBase.Value = hasBase;
        }

        // ---- Glow, clients only (TowerSession.UpdateVisuals). Emissive4 follows intake / cap, eased so the 100-tick
        // display updates do not step. Set again every update: a model change (build stage, damage) resets it.

        float glow;

        public void UpdateGlow()
        {
            float want = 0;
            if(syncIntake != null && Block.IsWorking)
                want = MathHelper.Clamp(syncIntake.Value / Config.ReceiverIntakeCapMW, 0, 1);
            glow += (want - glow) * Config.GlowSmoothing;
            if(Math.Abs(want - glow) < 0.002f)
                glow = want;

            Color c = glow < 0.5f
                ? Color.Lerp(Config.GlowLow, Config.GlowMid, glow * 2)
                : Color.Lerp(Config.GlowMid, Config.GlowHigh, glow * 2 - 1);
            // A faint glow as soon as any heat arrives, so a single heliostat shows.
            float intensity = glow > 0.001f ? 0.1f + 0.9f * glow : 0;
            Block.SetEmissiveParts("Emissive4", glow > 0.001f ? c : Color.Black, intensity);
        }

        void Refresh()
        {
            Block.RefreshCustomInfo();
            Block.SetDetailedInfoDirty();
        }

        void AppendInfo(IMyTerminalBlock b, StringBuilder sb)
        {
            if(syncIntake == null)
                return;
            sb.Append($"Heliostats aimed here: {syncAimed.Value}\n");
            sb.Append($"Incoming heat: {syncIncoming.Value:0.0} MW\n");
            sb.Append($"Intake: {syncIntake.Value:0.0} / {Config.ReceiverIntakeCapMW:0} MW\n");
            if(!Block.CubeGrid.IsStatic)
                sb.Append("Not on a station: convert the grid to station.\n");
            else if(!syncHasBase.Value)
                sb.Append("No solar tower base on this grid: the heat is wasted.\n");
            else if(syncIncoming.Value > Config.ReceiverIntakeCapMW)
                sb.Append("Intake limit reached: the extra heat is wasted.\n");
        }
    }
}
