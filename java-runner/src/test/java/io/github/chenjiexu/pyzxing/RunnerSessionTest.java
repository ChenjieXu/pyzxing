package io.github.chenjiexu.pyzxing;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.google.zxing.BarcodeFormat;
import com.google.zxing.client.j2se.BufferedImageLuminanceSource;
import com.google.zxing.client.j2se.MatrixToImageWriter;
import com.google.zxing.qrcode.QRCodeWriter;
import java.awt.image.BufferedImage;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Random;
import javax.imageio.ImageIO;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class RunnerSessionTest {
  private static final ObjectMapper JSON = new ObjectMapper();
  private static final String MEMORY = "memory:///image";
  private static final byte[] HANDSHAKE = "PYZXING/1\n".getBytes(StandardCharsets.US_ASCII);
  private final ByteArrayOutputStream requests = new ByteArrayOutputStream();

  @TempDir
  Path tempDirectory;

  @Test
  void alternatesFilesAndEncodedImagesWithoutLeakingHints() throws Exception {
    Path path = tempDirectory.resolve("条码 #1.png");
    BufferedImage qr = MatrixToImageWriter.toBufferedImage(
        new QRCodeWriter().encode("session", BarcodeFormat.QR_CODE, 160, 160));
    ImageIO.write(qr, "png", path.toFile());
    byte[] png = Files.readAllBytes(path);
    String uri = path.toUri().toASCIIString();
    request(new byte[0], uri, "--multi");
    request(png, MEMORY, "--possible-formats", "CODE_39");
    request(png, MEMORY, "--possible-formats", "INVALID");
    request(new byte[]{1, 2, 3}, MEMORY);
    request(png, MEMORY, "--multi");
    DataInputStream output = run(0);
    JsonNode file = response(output, 0);
    assertEquals(uri, file.path("input").asText());
    assertEquals("session", file.path("text").asText());
    assertEquals("not_found", response(output, 0).path("status").asText());
    assertEquals("INVALID_FORMAT", response(output, 2).at("/error/code").asText());
    assertEquals("INVALID_IMAGE", response(output, 3).at("/error/code").asText());
    JsonNode memory = response(output, 0);
    assertEquals(MEMORY, memory.path("input").asText());
    assertEquals(file.path("raw_bytes_base64"), memory.path("raw_bytes_base64"));
    assertEquals(file.path("points"), memory.path("points"));
    assertEquals(-1, output.read());
  }

  @Test
  void decodesGrayscaleAndRgbPixelsAndPreservesTheirSamples() throws Exception {
    int side = 180;
    var qr = new QRCodeWriter().encode("raw", BarcodeFormat.QR_CODE, side, side);
    for (int channels : List.of(1, 3)) {
      byte[] pixels = new byte[side * side * channels];
      for (int i = 0; i < side * side; i++) {
        Arrays.fill(pixels, i * channels, (i + 1) * channels,
            (byte) (qr.get(i % side, i / side) ? 32 : 235));
      }
      raw(pixels, side, side, channels);
    }
    DataInputStream output = run(0);
    assertEquals("raw", response(output, 0).path("text").asText());
    assertEquals("raw", response(output, 0).path("text").asText());
    assertEquals(-1, output.read());

    byte[] samples = {32, 64, (byte) 180};
    BufferedImage gray = RunnerSession.pixels(samples, 3, 1, 1);
    assertEquals(BufferedImage.TYPE_BYTE_GRAY, gray.getType());
    assertArrayEquals(samples, (byte[]) gray.getRaster().getDataElements(0, 0, 3, 1, null));
  }

  @Test
  void rawRgbMatchesZxingLuminance() {
    int width = 257;
    int height = 64;
    byte[] rgb = new byte[width * height * 3];
    new Random(42).nextBytes(rgb);
    BufferedImage reference = new BufferedImage(width, height, BufferedImage.TYPE_3BYTE_BGR);
    reference.getRaster().setDataElements(0, 0, width, height, rgb);
    byte[] expected = new BufferedImageLuminanceSource(reference).getMatrix();
    BufferedImage image = RunnerSession.pixels(rgb, width, height, 3);
    assertArrayEquals(expected, new BufferedImageLuminanceSource(image).getMatrix());
  }

  @Test
  void rejectsInvalidPixelSizesBeforeAllocatingAnImageAndRecovers() throws Exception {
    byte[] pixels = {1, 2, 3, 4};
    raw(pixels, 1, 1, 4);
    raw(pixels, 2, 2, 3);
    raw(pixels, 0, 1, 1);
    raw(pixels, Integer.MAX_VALUE, Integer.MAX_VALUE, 3);
    raw(pixels, 2, 2, 1);
    DataInputStream output = run(0);
    for (int i = 0; i < 4; i++) {
      assertEquals("INVALID_IMAGE", response(output, 3).at("/error/code").asText());
    }
    assertEquals("not_found", response(output, 0).path("status").asText());
    assertEquals(-1, output.read());
  }

  @Test
  void rejectsMalformedAndTruncatedFramesWithoutEmittingPartialResponses() throws Exception {
    for (String header : List.of("{}", "[]", "not-json", "{\"args\":[],\"size\":-1}",
        "{\"args\":[],\"size\":52428801}", "{\"args\":[1],\"size\":0}",
        "{\"args\":[],\"size\":0,\"size\":0}", "{\"args\":[],\"size\":1}")) {
      requests.reset();
      frame(header.getBytes(StandardCharsets.UTF_8), new byte[0]);
      assertEquals(-1, run(2).read());
    }
    for (int length : new int[]{-1, 0, 65537, 100}) {
      requests.reset();
      new DataOutputStream(requests).writeInt(length);
      assertEquals(-1, run(2).read());
    }
    requests.reset();
    requests.write(0);
    assertEquals(-1, run(2).read());
  }

  private void request(byte[] body, String... args) throws IOException {
    frame(JSON.writeValueAsBytes(Map.of("args", args, "size", body.length)), body);
  }

  private void raw(byte[] body, int width, int height, int channels) throws IOException {
    frame(JSON.writeValueAsBytes(Map.of("args", List.of(MEMORY), "size", body.length,
        "width", width, "height", height, "channels", channels)), body);
  }

  private void frame(byte[] header, byte[] body) throws IOException {
    new DataOutputStream(requests).writeInt(header.length);
    requests.write(header);
    requests.write(body);
  }

  private DataInputStream run(int expectedExit) throws IOException {
    ByteArrayOutputStream output = new ByteArrayOutputStream();
    ByteArrayOutputStream diagnostics = new ByteArrayOutputStream();
    int exit = RunnerSession.run(new ByteArrayInputStream(requests.toByteArray()), output,
        new PrintStream(diagnostics, true, StandardCharsets.UTF_8));
    assertEquals(expectedExit, exit, diagnostics::toString);
    DataInputStream data = new DataInputStream(new ByteArrayInputStream(output.toByteArray()));
    assertArrayEquals(HANDSHAKE, data.readNBytes(HANDSHAKE.length));
    return data;
  }

  private static JsonNode response(DataInputStream data, int expectedExit) throws IOException {
    assertEquals(expectedExit, data.readInt());
    byte[] jsonl = new byte[data.readInt()];
    data.readFully(jsonl);
    assertNotEquals(0, jsonl.length);
    assertEquals('\n', jsonl[jsonl.length - 1]);
    return JSON.readTree(jsonl);
  }
}
