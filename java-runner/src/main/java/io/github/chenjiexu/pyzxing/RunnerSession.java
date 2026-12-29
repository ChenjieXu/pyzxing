package io.github.chenjiexu.pyzxing;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.github.chenjiexu.pyzxing.PyzxingRunner.RunnerException;
import java.awt.image.BufferedImage;
import java.awt.image.DataBufferByte;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import javax.imageio.ImageIO;

/** Length-prefixed requests and responses for a single long-lived decoder. */
final class RunnerSession {
  private static final int MAX_HEADER = 64 * 1024;
  private static final int MAX_BODY = 50 * 1024 * 1024;
  private static final Set<String> FIELDS = Set.of("args", "size", "width", "height", "channels");
  private static final ObjectMapper JSON = new ObjectMapper()
      .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
      .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

  private RunnerSession() {}

  static int run(InputStream stdin, OutputStream stdout, PrintStream stderr) {
    DataInputStream input = new DataInputStream(stdin);
    DataOutputStream output = new DataOutputStream(stdout);
    boolean cache = ImageIO.getUseCache();
    ImageIO.setUseCache(false);
    // Regular decode failures are already in the JSONL. Never fill a stderr pipe.
    try (PrintStream quiet = new PrintStream(OutputStream.nullOutputStream())) {
      output.writeBytes("PYZXING/1\n");
      output.flush();
      while (true) {
        byte[] prefix = input.readNBytes(4);
        if (prefix.length == 0) {
          return 0;
        }
        if (prefix.length != 4) {
          throw new IOException("Truncated header length");
        }
        Frame frame = readFrame(input, ByteBuffer.wrap(prefix).getInt());
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        int code;
        try (PrintStream records = new PrintStream(bytes, true, StandardCharsets.UTF_8)) {
          code = PyzxingRunner.execute(frame.args(), records, quiet, frame);
        }
        output.writeInt(code);
        output.writeInt(bytes.size());
        bytes.writeTo(output);
        output.flush();
      }
    } catch (IOException exception) {
      stderr.println("pyzxing-runner: invalid or interrupted session frame");
      return 2;
    } finally {
      ImageIO.setUseCache(cache);
    }
  }

  private static Frame readFrame(DataInputStream input, int length) throws IOException {
    if (length <= 0 || length > MAX_HEADER) {
      throw new IOException("Invalid header length");
    }
    byte[] encoded = new byte[length];
    input.readFully(encoded);
    String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(encoded)).toString();
    JsonNode header = JSON.readTree(text);
    if (!header.isObject() || !header.path("args").isArray() || !header.path("size").isInt()) {
      throw new IOException("Invalid request header");
    }
    for (var keys = header.fieldNames(); keys.hasNext();) {
      if (!FIELDS.contains(keys.next())) {
        throw new IOException("Unexpected request field");
      }
    }
    int size = header.get("size").intValue();
    if (size < 0 || size > MAX_BODY || (size == 0 && header.size() != 2)) {
      throw new IOException("Invalid payload length");
    }
    JsonNode arguments = header.get("args");
    String[] args = new String[arguments.size()];
    for (int i = 0; i < args.length; i++) {
      args[i] = arguments.get(i).textValue();
      if (args[i] == null) {
        throw new IOException("Expected a string argument");
      }
    }
    byte[] body = new byte[size];
    input.readFully(body);
    return new Frame(args, header, body);
  }

  record Frame(String[] args, JsonNode header, byte[] body) {
    BufferedImage image(String input) throws RunnerException {
      if (!"memory:///image".equals(input)) {
        throw new RunnerException("INVALID_INPUT_URI", "Expected memory:///image", input);
      }
      if (header.size() == 2) {
        try {
          BufferedImage image = ImageIO.read(new ByteArrayInputStream(body));
          if (image != null) {
            return image;
          }
        } catch (IOException exception) {
          throw new RunnerException("INVALID_IMAGE", "Image could not be read", input, exception);
        }
        throw new RunnerException("INVALID_IMAGE", "Input is not a supported image", input);
      }
      int width = header.path("width").intValue();
      int height = header.path("height").intValue();
      int channels = header.path("channels").intValue();
      // Compare a two-factor product in long; multiplying all three could overflow.
      if (!header.path("width").isInt() || !header.path("height").isInt()
          || !header.path("channels").isInt() || width <= 0 || height <= 0
          || (channels != 1 && channels != 3) || body.length % channels != 0
          || (long) width * height != body.length / channels) {
        throw new RunnerException("INVALID_IMAGE", "Invalid pixel dimensions or channels", input);
      }
      return pixels(body, width, height, channels);
    }
  }

  static BufferedImage pixels(byte[] body, int width, int height, int channels) {
    BufferedImage image = new BufferedImage(width, height, BufferedImage.TYPE_BYTE_GRAY);
    byte[] gray = ((DataBufferByte) image.getRaster().getDataBuffer()).getData();
    if (channels == 1) {
      System.arraycopy(body, 0, gray, 0, gray.length);
    } else {
      // Same integer luminance as ZXing's BufferedImageLuminanceSource, without
      // building a BGR image and converting it back to packed RGB row by row.
      for (int i = 0, offset = 0; i < gray.length; i++, offset += 3) {
        int red = body[offset] & 255;
        int green = body[offset + 1] & 255;
        int blue = body[offset + 2] & 255;
        gray[i] = (byte) ((306 * red + 601 * green + 117 * blue + 512) >> 10);
      }
    }
    return image;
  }
}
