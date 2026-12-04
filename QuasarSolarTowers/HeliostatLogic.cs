using System;
using System.Collections.Generic;
using System.Text;
using Sandbox.Common.ObjectBuilders;
using Sandbox.ModAPI;
using VRage.Game.Components;
using VRage.Game.ModAPI;
using VRage.Game.ModAPI.Network;
using VRage.ModAPI;
using VRage.ObjectBuilders;
using VRage.Sync;
using VRageMath;

namespace QuasarSolarTowers
{
    public enum HeliostatStatus
    {
        Starting,
        Off,
        NotStation,
        NoReceiver,
        NoSun,
        Reflecting,
    }

    // A sun-tracking mirror. The server evaluates it (TowerSession, staggered): sun visible, nearest visible receiver
    // in range with the same owner or faction, and the heat it sends there. Clients see the results through the
    // synced fields.
    [MyEntityComponentDescriptor(typeof(MyObjectBuilder_UpgradeModule), false, "QST_LG_Heliostat")]
    public class HeliostatLogic : MyGameLogicComponent
    {
        public IMyUpgradeModule Block;

        // Server state
        public ReceiverLogic Target;
        public float ThermalMW;
        public int Phase;
        int relinkCountdown;

        MySync<int, SyncDirection.FromServer> syncStatus = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<long, SyncDirection.FromServer> syncTargetId = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncThermal = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncCosine = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncDistance = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block

        public override void Init(MyObjectBuilder_EntityBase objectBuilder)
        {
            Block = (IMyUpgradeModule)Entity;
            NeedsUpdate |= MyEntityUpdateEnum.BEFORE_NEXT_FRAME;
        }

        public override void UpdateOnceBeforeFrame()
        {
            if(Block.CubeGrid?.Physics == null || TowerSession.Instance == null)
                return;

            TowerSession.Instance.Register(this);
            Block.AppendingCustomInfo += AppendInfo;
            if(syncStatus != null)
            {
                syncStatus.ValueChanged += OnSyncChanged;
                syncThermal.ValueChanged += OnSyncChanged;
                syncTargetId.ValueChanged += OnSyncChanged;
            }
        }

        public override void Close()
        {
            TowerSession.Instance?.Unregister(this);
            if(Block != null)
                Block.AppendingCustomInfo -= AppendInfo;
        }

        // Server, once per Config.HeliostatPeriod ticks.
        public void Evaluate(Vector3D sun, List<ReceiverLogic> receivers)
        {
            HeliostatStatus status;
            float cosine = 0, distance = 0;
            ThermalMW = 0;

            Vector3D p = Block.WorldAABB.Center; // the mirror's pivot is the block's centre

            if(!Block.IsWorking)
            {
                status = HeliostatStatus.Off;
                Target = null;
            }
            else if(!Block.CubeGrid.IsStatic)
            {
                status = HeliostatStatus.NotStation;
                Target = null;
            }
            else
            {
                if(Target != null && (!Target.IsValidFor(this, p) || !ClearLine(p, Target)))
                    Target = null;
                if(Target == null || --relinkCountdown <= 0)
                {
                    Target = FindReceiver(p, receivers);
                    relinkCountdown = Config.RelinkEvaluations;
                }

                if(Target == null)
                    status = HeliostatStatus.NoReceiver;
                else
                {
                    Vector3D toReceiver = Target.AimPoint - p;
                    distance = (float)toReceiver.Normalize();
                    // The mirror's normal bisects sun and receiver; it catches cos(half the angle between them).
                    cosine = (float)Math.Sqrt(Math.Max(0, (1 + Vector3D.Dot(sun, toReceiver)) / 2));

                    if(!SunVisible(p, sun))
                        status = HeliostatStatus.NoSun;
                    else
                    {
                        status = HeliostatStatus.Reflecting;
                        ThermalMW = Config.HeliostatThermalMW * cosine * Falloff(distance);
                    }
                }
            }

            if(syncStatus == null)
                return;
            syncStatus.Value = (int)status;
            syncTargetId.Value = Target != null ? Target.Block.EntityId : 0;
            Sync(syncThermal, ThermalMW, 0.002f);
            Sync(syncCosine, cosine, 0.005f);
            Sync(syncDistance, distance, 1f);
        }

        static void Sync(MySync<float, SyncDirection.FromServer> s, float v, float tolerance)
        {
            if(Math.Abs(s.Value - v) > tolerance || (v == 0 && s.Value != 0))
                s.Value = v;
        }

        static float Falloff(double d)
        {
            if(d <= Config.FullRange)
                return 1f;
            double t = Math.Min(1, (d - Config.FullRange) / (Config.MaxRange - Config.FullRange));
            return (float)(1 - t * (1 - Config.FalloffAtMaxRange));
        }

        ReceiverLogic FindReceiver(Vector3D p, List<ReceiverLogic> receivers)
        {
            ReceiverLogic best = null;
            double bestDist = double.MaxValue;
            // Few receivers per world: try them nearest first, the first one in sight wins.
            for(int pass = 0; pass < receivers.Count; pass++)
            {
                ReceiverLogic next = null;
                double nextDist = double.MaxValue;
                foreach(var r in receivers)
                {
                    double d = Vector3D.DistanceSquared(p, r.AimPoint);
                    if(d < nextDist && (best == null || d > bestDist) && r.IsValidFor(this, p))
                    {
                        next = r;
                        nextDist = d;
                    }
                }
                if(next == null)
                    return null;
                if(ClearLine(p, next))
                    return next;
                best = next;
                bestDist = nextDist;
            }
            return null;
        }

        static bool SunVisible(Vector3D p, Vector3D sun)
        {
            IHitInfo hit;
            return !MyAPIGateway.Physics.CastLongRay(p + sun * Config.RayStartOffset, p + sun * Config.SunRayLength, out hit, true);
        }

        // Nothing in the way between this heliostat and the receiver, other than the receiver itself.
        static bool ClearLine(Vector3D p, ReceiverLogic r)
        {
            Vector3D to = r.AimPoint;
            Vector3D dir = Vector3D.Normalize(to - p);
            IHitInfo hit;
            if(!MyAPIGateway.Physics.CastRay(p + dir * Config.RayStartOffset, to, out hit))
                return true;
            if(hit.HitEntity != r.Block.CubeGrid)
                return false;
            BoundingBoxD box = r.Block.WorldAABB.Inflate(0.5);
            return box.Contains(hit.Position) != ContainmentType.Disjoint;
        }

        void OnSyncChanged(MySync<int, SyncDirection.FromServer> s) { Refresh(); }
        void OnSyncChanged(MySync<float, SyncDirection.FromServer> s) { Refresh(); }
        void OnSyncChanged(MySync<long, SyncDirection.FromServer> s) { Refresh(); }

        void Refresh()
        {
            Block.RefreshCustomInfo();
            Block.SetDetailedInfoDirty();
        }

        void AppendInfo(IMyTerminalBlock b, StringBuilder sb)
        {
            if(syncStatus == null)
                return;
            sb.Append("Status: ");
            switch((HeliostatStatus)syncStatus.Value)
            {
                case HeliostatStatus.Starting: sb.Append("Starting"); break;
                case HeliostatStatus.Off: sb.Append("Off or damaged"); break;
                case HeliostatStatus.NotStation: sb.Append("Not on a station (convert the grid to station)"); break;
                case HeliostatStatus.NoReceiver: sb.Append($"No solar receiver in sight within {Config.MaxRange:0} m"); break;
                case HeliostatStatus.NoSun: sb.Append("No sunlight"); break;
                case HeliostatStatus.Reflecting: sb.Append("Reflecting"); break;
            }
            sb.Append('\n');

            var target = MyAPIGateway.Entities.GetEntityById(syncTargetId.Value) as IMyTerminalBlock;
            if(target != null)
            {
                sb.Append("Receiver: ").Append(target.CustomName).Append($" ({syncDistance.Value:0} m)\n");
                sb.Append($"Angle efficiency: {syncCosine.Value * 100:0} %\n");
            }
            sb.Append($"Heat sent: {syncThermal.Value * 1000:0} kW\n");
        }
    }
}
