import org.apache.hadoop.hdfs.server.datanode.DataNodeLayoutVersion;
import org.apache.hadoop.hdfs.server.namenode.NameNodeLayoutVersion;
import org.apache.hadoop.util.VersionInfo;

/** 第11章：この版の Hadoop が書く、記録の形の番号を表示する */
public class Layout {
    public static void main(String[] args) {
        System.out.printf("%s  NameNode %d  DataNode %d%n", VersionInfo.getVersion(),
            NameNodeLayoutVersion.CURRENT_LAYOUT_VERSION, DataNodeLayoutVersion.getCurrentLayoutVersion());
    }
}
