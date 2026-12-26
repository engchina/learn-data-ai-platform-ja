package shiosai.operator;

import static io.javaoperatorsdk.operator.api.config.informer.InformerEventSourceConfiguration.from;

import io.fabric8.kubernetes.api.model.ConfigMap;
import io.fabric8.kubernetes.api.model.GenericKubernetesResource;
import io.javaoperatorsdk.operator.api.reconciler.Cleaner;
import io.javaoperatorsdk.operator.api.reconciler.Context;
import io.javaoperatorsdk.operator.api.reconciler.ControllerConfiguration;
import io.javaoperatorsdk.operator.api.reconciler.DeleteControl;
import io.javaoperatorsdk.operator.api.reconciler.ErrorStatusUpdateControl;
import io.javaoperatorsdk.operator.api.reconciler.EventSourceContext;
import io.javaoperatorsdk.operator.api.reconciler.Reconciler;
import io.javaoperatorsdk.operator.api.reconciler.UpdateControl;
import io.javaoperatorsdk.operator.processing.GroupVersionKind;
import io.javaoperatorsdk.operator.processing.event.ResourceID;
import io.javaoperatorsdk.operator.processing.event.source.EventSource;
import io.javaoperatorsdk.operator.processing.event.source.informer.InformerEventSource;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/** 宣言と、いまの状態を比べ、違いを直す */
@ControllerConfiguration
public class PipelineReconciler implements Reconciler<StreamPipeline>, Cleaner<StreamPipeline> {
    private static final Logger log = LoggerFactory.getLogger("pipeline");
    static final GroupVersionKind TOPIC = new GroupVersionKind("kafka.strimzi.io", "v1", "KafkaTopic");
    static final GroupVersionKind JOB = new GroupVersionKind("flink.apache.org", "v1beta1", "FlinkDeployment");
    private final String kafka;
    private InformerEventSource<GenericKubernetesResource, StreamPipeline> topics;
    private InformerEventSource<GenericKubernetesResource, StreamPipeline> jobs;
    private InformerEventSource<ConfigMap, StreamPipeline> sqls;

    PipelineReconciler(String kafkaNamespace) {
        kafka = kafkaNamespace;
    }

    /** 見張るもの。作った物が変わったり、消えたりしたら、その持ち主の宣言で reconcile が呼ばれる */
    @Override
    public List<EventSource<?, StreamPipeline>> prepareEventSources(
            EventSourceContext<StreamPipeline> context) {
        String mine = Desired.LABEL + "=" + Desired.LABEL_VALUE;
        topics = new InformerEventSource<>(
                from(TOPIC, StreamPipeline.class).withName("topics")
                    .withLabelSelector(mine)
                    .withNamespaces(Set.of(kafka))
                    .withSecondaryToPrimaryMapper(
                        PipelineReconciler::owner)
                    .build(), context);
        jobs = new InformerEventSource<>(
                from(JOB, StreamPipeline.class).withName("jobs")
                    .withLabelSelector(mine).build(), context);
        sqls = new InformerEventSource<>(
                from(ConfigMap.class, StreamPipeline.class).withName("sql")
                    .withLabelSelector(mine).build(), context);
        return List.of(topics, jobs, sqls);
    }

    @Override
    public UpdateControl<StreamPipeline> reconcile(
            StreamPipeline p, Context<StreamPipeline> context) {
        String name = p.getMetadata().getName();
        var topic = context.getSecondaryResource(
                GenericKubernetesResource.class, "topics");
        var job = context.getSecondaryResource(
                GenericKubernetesResource.class, "jobs");
        if (topic.isEmpty()) {
            log.info("{}：トピック {} がないので、作る", name,
                    p.getSpec().output.topic);
        }
        if (job.isEmpty()) {
            log.info("{}：Flink のジョブがないので、作る", name);
        }
        // 同じ内容なら、API サーバーは何も変えない。何度呼ばれてもよい
        var api = context.resourceOperations();
        api.serverSideApply(withNamespace(Desired.topic(p)), topics);
        api.serverSideApply(Desired.sql(p), sqls);
        api.serverSideApply(Desired.job(p), jobs);

        PipelineStatus now = status(p, topic, job);
        if (same(p.getStatus(), now)) {
            return UpdateControl.noUpdate();
        }
        log.info("{}：トピック {}、ジョブ {}", name, now.topic, now.job);
        p.setStatus(now);
        return UpdateControl.patchStatus(p);
    }

    /** いまの状態を、宣言の status に書く形にする */
    private static PipelineStatus status(StreamPipeline p, Optional<GenericKubernetesResource> topic, Optional<GenericKubernetesResource> job) {
        PipelineStatus now = new PipelineStatus();
        now.observedGeneration = p.getMetadata().getGeneration();
        now.topic = topic.map(t -> ready(t) ? "Ready" : "NotReady").orElse("Creating");
        now.job = job.map(j -> Objects.toString(j.get("status", "jobStatus", "state"), "Starting")).orElse("Creating");
        now.message = job.map(j -> Objects.toString(j.get("status", "error"), "")).orElse("");
        return now;
    }

    /** 宣言が消された。ジョブと SQL は、持ち主と一緒に消える。トピックはデータなので、残す */
    @Override
    public DeleteControl cleanup(StreamPipeline p, Context<StreamPipeline> context) {
        log.info("{}：宣言が消された。トピック {} は、データなので残す", p.getMetadata().getName(), p.getSpec().output.topic);
        return DeleteControl.defaultDelete();
    }

    @Override
    public ErrorStatusUpdateControl<StreamPipeline> updateErrorStatus(StreamPipeline p, Context<StreamPipeline> context, Exception e) {
        PipelineStatus s = Objects.requireNonNullElseGet(p.getStatus(), PipelineStatus::new);
        s.message = e.getMessage();
        p.setStatus(s);
        return ErrorStatusUpdateControl.patchStatus(p);
    }

    /** トピックの注釈から、持ち主の宣言を引く */
    private static Set<ResourceID> owner(GenericKubernetesResource topic) {
        var a = topic.getMetadata().getAnnotations();
        if (a == null || !a.containsKey(Desired.OWNER)) {
            return Set.of();
        }
        return Set.of(new ResourceID(
                a.get(Desired.OWNER), a.get(Desired.OWNER_NS)));
    }

    private GenericKubernetesResource withNamespace(GenericKubernetesResource topic) {
        topic.getMetadata().setNamespace(kafka);
        return topic;
    }

    private static boolean ready(GenericKubernetesResource t) {
        return "True".equals(t.get("status", "conditions", 0, "status")) && "Ready".equals(t.get("status", "conditions", 0, "type"));
    }

    private static boolean same(PipelineStatus a, PipelineStatus b) {
        return a != null && Objects.equals(a.observedGeneration, b.observedGeneration) && Objects.equals(a.topic, b.topic)
                && Objects.equals(a.job, b.job) && Objects.equals(a.message, b.message);
    }
}
