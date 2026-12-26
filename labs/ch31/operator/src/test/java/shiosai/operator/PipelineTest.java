package shiosai.operator;

import static org.awaitility.Awaitility.await;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.fabric8.kubeapitest.junit.EnableKubeAPIServer;
import io.fabric8.kubernetes.api.model.GenericKubernetesResource;
import io.fabric8.kubernetes.api.model.NamespaceBuilder;
import io.fabric8.kubernetes.api.model.ObjectMetaBuilder;
import io.fabric8.kubernetes.client.KubernetesClient;
import io.fabric8.kubernetes.client.KubernetesClientException;
import io.fabric8.kubernetes.client.dsl.Resource;
import io.javaoperatorsdk.operator.Operator;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/** 本物の API サーバーだけを立てて、オペレーターを動かす。Kafka も Flink も要らない */
@EnableKubeAPIServer
class PipelineTest {
    static KubernetesClient client;
    static Operator operator;

    @BeforeAll
    static void start() {
        for (String ns : List.of("streaming", "kafka")) {
            client.resource(new NamespaceBuilder().withMetadata(new ObjectMetaBuilder().withName(ns).build()).build()).create();
        }
        for (String file : List.of("/crds/topic.yaml", "/crds/job.yaml", "/META-INF/fabric8/streampipelines.shiosai.example-v1.yml")) {
            client.load(PipelineTest.class.getResourceAsStream(file)).serverSideApply();
        }
        operator = new Operator(o -> o.withKubernetesClient(client).withCloseClientOnStop(false));
        operator.register(new PipelineReconciler("kafka"), o -> o.settingNamespace("streaming"));
        await().ignoreExceptions().atMost(Duration.ofSeconds(20)).until(() -> { client.resources(StreamPipeline.class).inNamespace("streaming").list(); return true; });
        operator.start();
    }

    @AfterAll
    static void stop() {
        operator.stop();
    }

    @Test
    @DisplayName("宣言から、トピック、SQL、ジョブができる")
    void createsAll() {
        apply("made", 2);
        await().ignoreExceptions().untilAsserted(() -> {
            assertEquals(3, (Integer) topics("sales-made").get().get("spec", "partitions"));
            assertEquals(2, (Integer) jobs("made").get().get("spec", "job", "parallelism"));
            assertTrue(client.configMaps().inNamespace("streaming").withName("made-sql").get().getData().get("pipeline.sql").contains("'topic' = 'sales-made'"));
        });
    }

    @Test
    @DisplayName("手で消したトピックが、戻る")
    void restoresTopic() {
        apply("lost", 1);
        await().until(() -> topics("sales-lost").get() != null);
        String before = topics("sales-lost").get().getMetadata().getUid();
        topics("sales-lost").delete();
        await().untilAsserted(() -> {
            assertNotNull(topics("sales-lost").get());
            assertNotEquals(before, topics("sales-lost").get().getMetadata().getUid());
        });
    }

    @Test
    @DisplayName("手で変えた並列度が、宣言どおりに戻る")
    void restoresParallelism() {
        apply("bent", 1);
        await().until(() -> jobs("bent").get() != null);
        jobs("bent").edit(j -> {
            ((Map<String, Object>) ((Map<String, Object>) j.getAdditionalProperties().get("spec")).get("job")).put("parallelism", 4);
            return j;
        });
        await().untilAsserted(() -> assertEquals(1, (Integer) jobs("bent").get().get("spec", "job", "parallelism")));
    }

    @Test
    @DisplayName("宣言を消しても、トピックは残る")
    void keepsData() {
        apply("done", 1);
        await().until(() -> topics("sales-done").get() != null);
        pipelines("done").delete();
        await().untilAsserted(() -> assertNull(pipelines("done").get()));
        assertNotNull(topics("sales-done").get());
    }

    @Test
    @DisplayName("書けない名前のトピックは、受け付けない")
    void refusesTopic() {
        StreamPipeline p = pipeline("bad", 1);
        p.getSpec().output.topic = "orders-events";
        assertThrows(KubernetesClientException.class, () -> client.resource(p).create());
    }

    static void apply(String name, int parallelism) {
        client.resource(pipeline(name, parallelism)).create();
    }

    static StreamPipeline pipeline(String name, int parallelism) {
        StreamPipeline p = new StreamPipeline();
        p.setMetadata(new ObjectMetaBuilder().withName(name).withNamespace("streaming").build());
        PipelineSpec s = new PipelineSpec();
        s.input = new PipelineSpec.Input();
        s.input.topic = "clicks";
        s.input.columns = List.of("listing_id BIGINT");
        s.output = new PipelineSpec.Output();
        s.output.topic = "sales-" + name;
        s.output.key = List.of("listing_id");
        s.output.columns = List.of("listing_id BIGINT", "n BIGINT");
        s.query = "SELECT listing_id, COUNT(*) FROM input GROUP BY listing_id";
        s.parallelism = parallelism;
        p.setSpec(s);
        return p;
    }

    static Resource<StreamPipeline> pipelines(String name) {
        return client.resources(StreamPipeline.class).inNamespace("streaming").withName(name);
    }

    static Resource<GenericKubernetesResource> topics(String name) {
        return client.genericKubernetesResources("kafka.strimzi.io/v1", "KafkaTopic").inNamespace("kafka").withName(name);
    }

    static Resource<GenericKubernetesResource> jobs(String name) {
        return client.genericKubernetesResources("flink.apache.org/v1beta1", "FlinkDeployment").inNamespace("streaming").withName(name);
    }
}
