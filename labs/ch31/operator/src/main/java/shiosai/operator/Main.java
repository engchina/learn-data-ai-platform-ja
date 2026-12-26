package shiosai.operator;

import io.javaoperatorsdk.operator.Operator;
import io.javaoperatorsdk.operator.api.config.LeaderElectionConfiguration;

/** 二つ動かしても、働くのは一つだけ。もう一つは、控え */
public class Main {
    public static void main(String[] args) {
        String namespace = System.getenv("WATCH_NAMESPACE");
        Operator operator = new Operator(o -> o.withLeaderElectionConfiguration(new LeaderElectionConfiguration("pipeline-operator", namespace)));
        operator.register(new PipelineReconciler(System.getenv("KAFKA_NAMESPACE")), o -> o.settingNamespace(namespace));
        operator.start();
    }
}
