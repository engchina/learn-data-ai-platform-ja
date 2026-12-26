package shiosai.operator;

import io.fabric8.crd.generator.annotation.PrinterColumn;
import io.fabric8.generator.annotation.Default;
import io.fabric8.generator.annotation.Max;
import io.fabric8.generator.annotation.Min;
import io.fabric8.generator.annotation.Pattern;
import io.fabric8.generator.annotation.Required;
import java.util.List;

/** 使う人が書く、あるべき状態 */
public class PipelineSpec {
    @Required
    public Input input;
    @Required
    public Output output;
    /** 表 input から読み、表 output の列の順に返す SELECT */
    @Required
    public String query;
    @Default("1") @Min(1) @Max(4)
    @PrinterColumn(name = "Parallelism")
    public int parallelism = 1;

    public static class Input {
        @Required
        public String topic;
        /** 列の名前と、Flink の型。例：listing_id BIGINT */
        @Required
        public List<String> columns;
    }

    public static class Output {
        /** ない場合は、オペレーターが作る。利用者 flink が書ける名前に限る */
        @Required @Pattern("^(clicks|carts|sales)-[a-z0-9-]+$")
        public String topic;
        @Default("3") @Min(1) @Max(12)
        public int partitions = 3;
        /** 行を見分ける列。同じキーの行は、後の行で置き換わる */
        @Required
        public List<String> key;
        /** query が返す順に並べる */
        @Required
        public List<String> columns;
    }
}
